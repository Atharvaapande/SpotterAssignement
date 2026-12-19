import { useState } from 'react'
import { AlertOctagon, ShieldCheck, Truck } from 'lucide-react'
import { analyzeRoutes } from './services/api'
import type { AnalyzeRoutesPayload, AnalyzeRoutesResponse } from './types/routing'
import { SearchForm } from './components/SearchForm'
import { RouteCard } from './components/RouteCard'
import { RouteMap } from './components/RouteMap'
import { ForecastSlider } from './components/ForecastSlider'

export default function App() {
  const [data, setData] = useState<AnalyzeRoutesResponse | null>(null)
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [forecastHour, setForecastHour] = useState(0)
  const [showHeatmap, setShowHeatmap] = useState(true)

  const handleAnalyze = async (payload: AnalyzeRoutesPayload) => {
    setLoading(true)
    setError(null)
    try {
      const result = await analyzeRoutes(payload)
      setData(result)
      setSelectedRouteId(result.recommended_route_id ?? result.routes[0]?.id ?? null)
      setForecastHour(0)
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } }; message?: string })?.response?.data
          ?.detail ||
        (err as { message?: string })?.message ||
        'Failed to analyze routes. Please try again.'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="h-screen w-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden">
      {/* Header */}
      <header className="bg-slate-950 border-b border-slate-800 px-4 py-2.5 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-sky-500/15 border border-sky-500/30 flex items-center justify-center text-sky-400">
            <Truck className="w-4 h-4" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-slate-100">
              Spotter Weather-Aware Truck Routing
            </h1>
            <p className="text-[11px] text-slate-400">
              ETA-aligned corridor weather risk, load-weight rules & route safety ranking
            </p>
          </div>
        </div>
        {data && (
          <div className="hidden sm:flex items-center gap-2 text-xs text-slate-300 bg-slate-900 border border-slate-800 px-3 py-1 rounded-full">
            <span>Load: <strong>{data.load_weight_lb.toLocaleString()} lb</strong></span>
            <span className="text-slate-600">·</span>
            <span>Interval: <strong>{data.checkpoint_interval_miles} mi</strong></span>
          </div>
        )}
      </header>

      {/* Top Search & Configuration */}
      <SearchForm loading={loading} onAnalyze={handleAnalyze} />

      {/* Main Content: Left Route Comparison Panel + Interactive Map */}
      <div className="flex-1 flex flex-col md:flex-row min-h-0">
        <aside className="w-full md:w-88 lg:w-96 bg-slate-950 border-b md:border-b-0 md:border-r border-slate-800 p-3.5 overflow-y-auto shrink-0 space-y-3">
          {error && (
            <div className="rounded-xl bg-red-500/10 border border-red-500/30 p-3 text-xs text-red-300">
              {error}
            </div>
          )}

          {!data && !loading && !error && (
            <div className="rounded-xl bg-slate-900/60 border border-slate-800 p-5 text-center space-y-2">
              <ShieldCheck className="w-8 h-8 text-sky-400 mx-auto" />
              <h2 className="text-sm font-semibold text-slate-200">Ready to Analyze Corridor</h2>
              <p className="text-xs text-slate-400 leading-relaxed">
                Enter your origin, destination, departure time, and cargo weight above to compare
                3 routes with ETA-matched weather checkpoints.
              </p>
            </div>
          )}

          {loading && (
            <div className="space-y-2.5">
              {[0, 1, 2].map((i) => (
                <div
                  key={i}
                  className="h-32 rounded-xl bg-slate-900/70 border border-slate-800 animate-pulse"
                />
              ))}
            </div>
          )}

          {data && !loading && (
            <>
              {!data.has_safe_route && (
                <div className="rounded-xl bg-purple-500/15 border border-purple-500/40 p-3 flex items-start gap-2.5">
                  <AlertOctagon className="w-4 h-4 text-purple-300 shrink-0 mt-0.5" />
                  <div className="text-xs text-purple-200">
                    <strong className="block font-semibold">No Safe Route Available</strong>
                    All 3 route options contain No Travel weather or load-wind conditions. Delay
                    departure or reduce load exposure.
                  </div>
                </div>
              )}

              <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-slate-400 px-0.5">
                <span>Route Comparison ({data.routes.length})</span>
                <span>Priority: Safety → Time</span>
              </div>

              <div className="space-y-2.5">
                {data.routes.map((route, idx) => (
                  <RouteCard
                    key={route.id}
                    route={route}
                    index={idx}
                    selected={route.id === selectedRouteId}
                    onSelect={() => setSelectedRouteId(route.id)}
                  />
                ))}
              </div>
            </>
          )}
        </aside>

        <main className="flex-1 relative min-h-[360px]">
          <RouteMap
            data={data}
            selectedRouteId={selectedRouteId}
            onSelectRoute={setSelectedRouteId}
            forecastHour={forecastHour}
            showHeatmap={showHeatmap}
          />
        </main>
      </div>

      {/* Bottom 0-48h Forecast Slider & Legend */}
      <ForecastSlider
        departureTimeIso={data?.departure_time}
        forecastHour={forecastHour}
        onChangeHour={setForecastHour}
        showHeatmap={showHeatmap}
        onToggleHeatmap={() => setShowHeatmap((v) => !v)}
        disabled={!data}
      />
    </div>
  )
}
