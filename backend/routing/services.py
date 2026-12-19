import math
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Tuple
import requests
from django.conf import settings
from django.core.cache import cache

from weather.conversions import meters_to_miles

REQUEST_TIMEOUT = 15
HEADERS = {"User-Agent": "SpotterWeatherRouter/1.0"}


def geocode_place(query: str, limit: int = 5) -> List[dict]:
    """Geocode a place name using Photon (with Nominatim fallback), cached for 1 hour."""
    q = (query or "").strip()
    if len(q) < 2:
        return []

    cache_key = f"geo:{q.lower()}:{limit}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    results: List[dict] = []
    try:
        resp = requests.get(
            settings.PHOTON_BASE_URL,
            params={"q": q, "limit": limit, "lang": "en"},
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        for feat in resp.json().get("features", []):
            coords = feat.get("geometry", {}).get("coordinates", [])
            props = feat.get("properties", {})
            if len(coords) < 2:
                continue
            parts = [
                props.get("name"),
                props.get("city") or props.get("town") or props.get("county"),
                props.get("state"),
                props.get("country"),
            ]
            label = ", ".join(dict.fromkeys(p for p in parts if p))
            if not label:
                label = f"{coords[1]:.4f}, {coords[0]:.4f}"
            results.append(
                {
                    "label": label,
                    "lat": round(float(coords[1]), 6),
                    "lon": round(float(coords[0]), 6),
                }
            )
    except requests.RequestException:
        results = []

    if not results:
        try:
            resp = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q, "format": "json", "limit": limit},
                headers=HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            for item in resp.json():
                results.append(
                    {
                        "label": item.get("display_name", q),
                        "lat": round(float(item["lat"]), 6),
                        "lon": round(float(item["lon"]), 6),
                    }
                )
        except requests.RequestException:
            pass

    if results:
        cache.set(cache_key, results, timeout=3600)
    return results


def _osrm_query(waypoints_lon_lat: List[Tuple[float, float]], alternatives: int = 3) -> List[dict]:
    coord_str = ";".join(f"{lon:.6f},{lat:.6f}" for lon, lat in waypoints_lon_lat)
    url = f"{settings.OSRM_BASE_URL}/route/v1/driving/{coord_str}"
    params = {
        "alternatives": str(alternatives) if len(waypoints_lon_lat) == 2 else "false",
        "overview": "full",
        "geometries": "geojson",
        "annotations": "duration,distance",
        "steps": "false",
    }
    resp = requests.get(url, params=params, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != "Ok":
        return []
    return data.get("routes", [])


def _perpendicular_waypoint(
    origin: Tuple[float, float],
    dest: Tuple[float, float],
    fraction: float = 0.5,
    offset_ratio: float = 0.14,
) -> Tuple[float, float]:
    """Generate a waypoint (lon, lat) offset perpendicularly from the origin-dest chord."""
    lon1, lat1 = origin
    lon2, lat2 = dest
    mid_lon = lon1 + fraction * (lon2 - lon1)
    mid_lat = lat1 + fraction * (lat2 - lat1)

    cos_lat = max(0.2, math.cos(math.radians(mid_lat)))
    dx = (lon2 - lon1) * cos_lat
    dy = lat2 - lat1
    # Perpendicular vector (-dy, dx)
    perp_lon = (-dy * offset_ratio) / cos_lat
    perp_lat = dx * offset_ratio
    return (mid_lon + perp_lon, mid_lat + perp_lat)


def _format_osrm_route(raw: dict, idx: int) -> dict:
    coords = raw.get("geometry", {}).get("coordinates", [])
    distance_miles = round(meters_to_miles(float(raw.get("distance", 0.0))), 2)
    duration_seconds = int(round(float(raw.get("duration", 0.0))))

    seg_durations: List[float] = []
    for leg in raw.get("legs", []):
        ann = leg.get("annotation") or {}
        if ann.get("duration"):
            seg_durations.extend(float(d) for d in ann["duration"])

    if len(seg_durations) != max(0, len(coords) - 1):
        seg_durations = []

    legs = raw.get("legs", [])
    summary_parts = [leg.get("summary", "").strip() for leg in legs if leg.get("summary")]
    summary = " via ".join(dict.fromkeys(summary_parts)) or f"Route Option {idx + 1}"

    return {
        "id": f"route_{idx + 1}",
        "name": f"Route {chr(65 + idx)}",
        "summary": summary,
        "distance_miles": distance_miles,
        "duration_seconds": duration_seconds,
        "geometry": {
            "type": "LineString",
            "coordinates": coords,
        },
        "segment_durations": seg_durations,
    }


def fetch_three_routes(
    origin: Tuple[float, float],
    dest: Tuple[float, float],
) -> List[dict]:
    """
    Fetch up to 3 distinct driving routes between origin (lat, lon) and dest (lat, lon).
    Uses OSRM alternatives=3, and if fewer than 3 distinct routes are returned,
    queries perpendicular via-waypoints in parallel to guarantee 3 route options.
    """
    o_lon_lat = (origin[1], origin[0])
    d_lon_lat = (dest[1], dest[0])
    cache_key = f"routes:{origin[0]:.4f},{origin[1]:.4f}:{dest[0]:.4f},{dest[1]:.4f}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    raw_routes = _osrm_query([o_lon_lat, d_lon_lat], alternatives=3)

    # Deduplicate by (rounded distance, rounded duration)
    seen = set()
    unique_raw: List[dict] = []
    for r in raw_routes:
        sig = (round(r.get("distance", 0) / 500), round(r.get("duration", 0) / 60))
        if sig not in seen:
            seen.add(sig)
            unique_raw.append(r)

    if len(unique_raw) < 3:
        candidate_wps = [
            _perpendicular_waypoint(o_lon_lat, d_lon_lat, 0.5, 0.14),
            _perpendicular_waypoint(o_lon_lat, d_lon_lat, 0.5, -0.14),
            _perpendicular_waypoint(o_lon_lat, d_lon_lat, 0.35, 0.22),
            _perpendicular_waypoint(o_lon_lat, d_lon_lat, 0.65, -0.22),
        ]
        with ThreadPoolExecutor(max_workers=4) as pool:
            extra_lists = list(
                pool.map(lambda wp: _osrm_query([o_lon_lat, wp, d_lon_lat], alternatives=1), candidate_wps)
            )
        for extra in extra_lists:
            for r in extra:
                sig = (round(r.get("distance", 0) / 500), round(r.get("duration", 0) / 60))
                if sig not in seen:
                    seen.add(sig)
                    unique_raw.append(r)
                    if len(unique_raw) >= 3:
                        break
            if len(unique_raw) >= 3:
                break

    formatted = [_format_osrm_route(r, i) for i, r in enumerate(unique_raw[:3])]
    if formatted:
        cache.set(cache_key, formatted, timeout=600)
    return formatted
