import { useEffect, useRef } from 'react'
import * as maplibregl from 'maplibre-gl'
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import type { AnalyzeRoutesResponse, RiskLevel } from '../types/routing'
import { RISK_COLORS, RISK_LABELS, ROUTE_LINE_COLORS, formatEta } from '../utils/formatters'

maplibregl.setWorkerUrl(maplibreWorkerUrl)

interface RouteMapProps {
  data: AnalyzeRoutesResponse | null
  selectedRouteId: string | null
  onSelectRoute: (routeId: string) => void
  forecastHour: number
  showHeatmap: boolean
}

const BASE_MAP_STYLE = 'https://tiles.openfreemap.org/styles/dark'

function buildHeatmapGeoJSON(data: AnalyzeRoutesResponse | null, forecastHour: number) {
  if (!data) {
    return { type: 'FeatureCollection' as const, features: [] }
  }
  const features: {
    type: 'Feature'
    geometry: { type: 'Point'; coordinates: [number, number] }
    properties: { intensity: number }
  }[] = []
  for (const route of data.routes) {
    for (const cp of route.checkpoints) {
      const slot = cp.forecast_48h?.[forecastHour] ?? cp.forecast_48h?.[0]
      const score = slot ? slot.score : cp.risk_score
      const wind = slot ? slot.w : cp.weather.wind_mph
      const precip = slot ? slot.r + slot.s : cp.weather.rain_in_hr + cp.weather.snow_in_hr
      const intensity = Math.min(1, Math.max(0.12, (score + wind / 65 + precip) / 4.5))
      features.push({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [cp.longitude, cp.latitude] },
        properties: { intensity },
      })
    }
  }
  return { type: 'FeatureCollection' as const, features }
}

function buildRoutesGeoJSON(data: AnalyzeRoutesResponse | null, selectedRouteId: string | null) {
  if (!data) {
    return { type: 'FeatureCollection' as const, features: [] }
  }
  return {
    type: 'FeatureCollection' as const,
    features: data.routes.map((r, idx) => ({
      type: 'Feature' as const,
      geometry: r.geometry,
      properties: {
        id: r.id,
        color: ROUTE_LINE_COLORS[idx % ROUTE_LINE_COLORS.length],
        selected: r.id === selectedRouteId ? 1 : 0,
      },
    })),
  }
}

function buildCheckpointsGeoJSON(data: AnalyzeRoutesResponse | null, selectedRouteId: string | null) {
  if (!data) {
    return { type: 'FeatureCollection' as const, features: [] }
  }
  const activeRoute =
    data.routes.find((r) => r.id === selectedRouteId) ?? data.routes[0]
  if (!activeRoute) {
    return { type: 'FeatureCollection' as const, features: [] }
  }

  return {
    type: 'FeatureCollection' as const,
    features: activeRoute.checkpoints.map((cp, idx) => ({
      type: 'Feature' as const,
      geometry: { type: 'Point' as const, coordinates: [cp.longitude, cp.latitude] },
      properties: {
        idx,
        distance_miles: cp.distance_miles,
        eta: cp.eta,
        wind_mph: cp.weather.wind_mph,
        rain_in_hr: cp.weather.rain_in_hr,
        snow_in_hr: cp.weather.snow_in_hr,
        risk: cp.risk,
        risk_color: RISK_COLORS[cp.risk as RiskLevel],
        load_rule_applied: cp.load_rule_applied,
        forecast_available: cp.weather.forecast_available,
      },
    })),
  }
}

export function RouteMap({
  data,
  selectedRouteId,
  onSelectRoute,
  forecastHour,
  showHeatmap,
}: RouteMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)
  const mapLoadedRef = useRef(false)
  const markersRef = useRef<maplibregl.Marker[]>([])
  const popupRef = useRef<maplibregl.Popup | null>(null)
  const onSelectRouteRef = useRef(onSelectRoute)
  onSelectRouteRef.current = onSelectRoute

  const latestPropsRef = useRef({ data, selectedRouteId, forecastHour, showHeatmap })
  latestPropsRef.current = { data, selectedRouteId, forecastHour, showHeatmap }

  const applyRoutesAndMarkers = () => {
    const map = mapRef.current
    if (!map || !mapLoadedRef.current) return
    const { data: d, selectedRouteId: selId } = latestPropsRef.current

    const routeSrc = map.getSource('routes') as maplibregl.GeoJSONSource | undefined
    const cpSrc = map.getSource('checkpoints') as maplibregl.GeoJSONSource | undefined
    if (routeSrc) routeSrc.setData(buildRoutesGeoJSON(d, selId))
    if (cpSrc) cpSrc.setData(buildCheckpointsGeoJSON(d, selId))

    markersRef.current.forEach((m) => m.remove())
    markersRef.current = []

    if (d) {
      const originMarker = new maplibregl.Marker({ color: '#38bdf8' })
        .setLngLat([d.origin.lon, d.origin.lat])
        .setPopup(new maplibregl.Popup({ offset: 16 }).setText(`Origin: ${d.origin.label}`))
        .addTo(map)
      const destMarker = new maplibregl.Marker({ color: '#34d399' })
        .setLngLat([d.destination.lon, d.destination.lat])
        .setPopup(new maplibregl.Popup({ offset: 16 }).setText(`Destination: ${d.destination.label}`))
        .addTo(map)
      markersRef.current.push(originMarker, destMarker)
    }
  }

  const applyHeatmap = () => {
    const map = mapRef.current
    if (!map || !mapLoadedRef.current) return
    const { data: d, forecastHour: fh, showHeatmap: show } = latestPropsRef.current

    const heatSrc = map.getSource('weather-heatmap') as maplibregl.GeoJSONSource | undefined
    if (heatSrc) heatSrc.setData(buildHeatmapGeoJSON(d, fh))
    if (map.getLayer('weather-heatmap-layer')) {
      map.setLayoutProperty('weather-heatmap-layer', 'visibility', show ? 'visible' : 'none')
    }
  }

  const fitToData = () => {
    const map = mapRef.current
    const { data: d } = latestPropsRef.current
    if (!map || !mapLoadedRef.current || !d || d.routes.length === 0) return

    const bounds = new maplibregl.LngLatBounds()
    for (const r of d.routes) {
      for (const coord of r.geometry.coordinates) {
        bounds.extend(coord)
      }
    }
    if (!bounds.isEmpty()) {
      map.fitBounds(bounds, { padding: 60, duration: 700 })
    }
  }

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    mapLoadedRef.current = false

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: BASE_MAP_STYLE,
      center: [-73.5, 41.3],
      zoom: 6,
    })

    map.addControl(new maplibregl.NavigationControl(), 'top-right')

    map.on('load', () => {
      map.addSource('weather-heatmap', {
        type: 'geojson',
        data: { type: 'FeatureCollection', features: [] },
      })
      map.addLayer({
        id: 'weather-heatmap-layer',
        type: 'heatmap',
        source: 'weather-heatmap',
        paint: {
          'heatmap-weight': ['get', 'intensity'],
          'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 4, 0.9, 10, 1.8],
          'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 4, 24, 10, 52],
          'heatmap-opacity': 0.65,
          'heatmap-color': [
            'interpolate',
            ['linear'],
            ['heatmap-density'],
            0, 'rgba(0,0,0,0)',
            0.2, 'rgba(34, 197, 94, 0.55)',
            0.45, 'rgba(234, 179, 8, 0.7)',
            0.7, 'rgba(249, 115, 22, 0.82)',
            0.9, 'rgba(239, 68, 68, 0.9)',
            1.0, 'rgba(168, 85, 247, 0.95)',
          ],
        },
      })

      map.addSource('routes', {
        type: 'geojson',
        data: { type: 'FeatureCollection', features: [] },
      })
      map.addLayer({
        id: 'routes-casing',
        type: 'line',
        source: 'routes',
        layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: {
          'line-color': '#020617',
          'line-width': ['case', ['==', ['get', 'selected'], 1], 8, 4],
          'line-opacity': ['case', ['==', ['get', 'selected'], 1], 0.85, 0.35],
        },
      })
      map.addLayer({
        id: 'routes-line',
        type: 'line',
        source: 'routes',
        layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: {
          'line-color': ['get', 'color'],
          'line-width': ['case', ['==', ['get', 'selected'], 1], 5, 2.5],
          'line-opacity': ['case', ['==', ['get', 'selected'], 1], 1, 0.45],
        },
      })

      map.addSource('checkpoints', {
        type: 'geojson',
        data: { type: 'FeatureCollection', features: [] },
      })
      map.addLayer({
        id: 'checkpoints-circle',
        type: 'circle',
        source: 'checkpoints',
        paint: {
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 5, 5, 10, 8],
          'circle-color': ['get', 'risk_color'],
          'circle-stroke-width': 2,
          'circle-stroke-color': '#0f172a',
        },
      })

      map.on('click', 'routes-line', (e: maplibregl.MapLayerMouseEvent) => {
        const id = e.features?.[0]?.properties?.id
        if (id) onSelectRouteRef.current(String(id))
      })

      map.on('click', 'checkpoints-circle', (e: maplibregl.MapLayerMouseEvent) => {
        const feat = e.features?.[0]
        if (!feat || feat.geometry.type !== 'Point') return
        const props = feat.properties as Record<string, unknown>
        const risk = String(props.risk) as RiskLevel
        const coords = feat.geometry.coordinates as [number, number]

        const html = `
          <div style="font-size:12px;min-width:190px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <strong style="color:#f8fafc;">Mile ${Number(props.distance_miles).toFixed(1)}</strong>
              <span style="padding:2px 7px;border-radius:999px;font-size:11px;font-weight:600;background:${RISK_COLORS[risk]}25;color:${RISK_COLORS[risk]};border:1px solid ${RISK_COLORS[risk]}60;">
                ${RISK_LABELS[risk]}
              </span>
            </div>
            <div style="color:#94a3b8;margin-bottom:6px;">ETA: <span style="color:#e2e8f0;">${formatEta(String(props.eta))}</span></div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;color:#cbd5e1;">
              <div>Wind: <strong>${Number(props.wind_mph).toFixed(1)} mph</strong></div>
              <div>Rain: <strong>${Number(props.rain_in_hr).toFixed(2)} in/hr</strong></div>
              <div>Snow: <strong>${Number(props.snow_in_hr).toFixed(2)} in/hr</strong></div>
            </div>
            ${props.load_rule_applied ? '<div style="margin-top:6px;font-size:11px;color:#fbbf24;">Load-weight rule upgraded risk</div>' : ''}
            ${props.forecast_available === false ? '<div style="margin-top:6px;font-size:11px;color:#f87171;">Forecast unavailable for this ETA</div>' : ''}
          </div>
        `
        popupRef.current?.remove()
        popupRef.current = new maplibregl.Popup({ offset: 12 })
          .setLngLat(coords)
          .setHTML(html)
          .addTo(map)
      })

      map.on('mouseenter', 'checkpoints-circle', () => {
        map.getCanvas().style.cursor = 'pointer'
      })
      map.on('mouseleave', 'checkpoints-circle', () => {
        map.getCanvas().style.cursor = ''
      })
      map.on('mouseenter', 'routes-line', () => {
        map.getCanvas().style.cursor = 'pointer'
      })
      map.on('mouseleave', 'routes-line', () => {
        map.getCanvas().style.cursor = ''
      })

      mapLoadedRef.current = true
      applyRoutesAndMarkers()
      applyHeatmap()
      fitToData()
    })

    mapRef.current = map
    return () => {
      mapLoadedRef.current = false
      markersRef.current.forEach((m) => m.remove())
      markersRef.current = []
      map.remove()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    applyRoutesAndMarkers()
  }, [data, selectedRouteId])

  useEffect(() => {
    fitToData()
  }, [data])

  useEffect(() => {
    applyHeatmap()
  }, [data, forecastHour, showHeatmap])

  return <div ref={containerRef} className="absolute inset-0 w-full h-full" />
}
