from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import requests
from django.conf import settings
from django.core.cache import cache

from .conversions import cm_to_inches

CHUNK_SIZE = 40
REQUEST_TIMEOUT = 15


def _parse_iso_utc(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _fetch_open_meteo_chunk(
    coords: List[Tuple[float, float]],
    start_date: str,
    end_date: str,
) -> List[Optional[dict]]:
    if not coords:
        return []

    lats = ",".join(f"{lat:.4f}" for lat, _ in coords)
    lons = ",".join(f"{lon:.4f}" for _, lon in coords)
    params = {
        "latitude": lats,
        "longitude": lons,
        "hourly": "wind_speed_10m,rain,snowfall,precipitation",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "UTC",
        "start_date": start_date,
        "end_date": end_date,
    }
    resp = requests.get(
        settings.OPEN_METEO_BASE_URL,
        params=params,
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    payload = resp.json()

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and "hourly" in payload:
        return [payload]
    return [None] * len(coords)


def fetch_weather_for_points(
    points: List[Tuple[float, float]],
    departure_dt: datetime,
    horizon_hours: int = 48,
) -> Dict[Tuple[float, float], Optional[dict]]:
    """
    Batch-fetch hourly weather forecasts from Open-Meteo for all (lat, lon) points.
    Returns a mapping from rounded (lat, lon) -> Open-Meteo hourly dict.
    """
    if not points:
        return {}

    dep_utc = departure_dt.astimezone(timezone.utc) if departure_dt.tzinfo else departure_dt.replace(tzinfo=timezone.utc)
    start_date = (dep_utc - timedelta(hours=1)).strftime("%Y-%m-%d")
    end_date = (dep_utc + timedelta(hours=horizon_hours + 24)).strftime("%Y-%m-%d")

    unique_keys = list(dict.fromkeys((round(lat, 2), round(lon, 2)) for lat, lon in points))
    results: Dict[Tuple[float, float], Optional[dict]] = {}
    missing: List[Tuple[float, float]] = []

    for key in unique_keys:
        cache_key = f"om:{key[0]}:{key[1]}:{start_date}:{end_date}"
        cached = cache.get(cache_key)
        if cached is not None:
            results[key] = cached
        else:
            missing.append(key)

    if missing:
        chunks = [missing[i : i + CHUNK_SIZE] for i in range(0, len(missing), CHUNK_SIZE)]
        try:
            with ThreadPoolExecutor(max_workers=min(4, len(chunks))) as pool:
                chunk_responses = list(
                    pool.map(lambda c: _fetch_open_meteo_chunk(c, start_date, end_date), chunks)
                )
            for chunk, resp_list in zip(chunks, chunk_responses):
                for key, item in zip(chunk, resp_list):
                    hourly = item.get("hourly") if isinstance(item, dict) else None
                    results[key] = hourly
                    if hourly is not None:
                        cache_key = f"om:{key[0]}:{key[1]}:{start_date}:{end_date}"
                        cache.set(cache_key, hourly, timeout=600)
        except requests.RequestException:
            for key in missing:
                results.setdefault(key, None)

    return results


def _extract_at_timestamp(hourly: Optional[dict], target_dt: datetime) -> dict:
    """Linearly interpolate hourly weather values at target_dt (UTC)."""
    if not hourly or not hourly.get("time"):
        return {
            "wind_mph": 0.0,
            "rain_in_hr": 0.0,
            "snow_in_hr": 0.0,
            "forecast_available": False,
        }

    times = hourly["time"]
    winds = hourly.get("wind_speed_10m") or []
    rains = hourly.get("rain") or []
    snows = hourly.get("snowfall") or []
    precips = hourly.get("precipitation") or []

    target_ts = target_dt.astimezone(timezone.utc).timestamp()
    parsed_ts = [_parse_iso_utc(t).timestamp() for t in times]

    if target_ts < parsed_ts[0] - 3600 or target_ts > parsed_ts[-1] + 3600:
        return {
            "wind_mph": 0.0,
            "rain_in_hr": 0.0,
            "snow_in_hr": 0.0,
            "forecast_available": False,
        }

    # Find bracketing indices
    idx = 0
    for i, ts in enumerate(parsed_ts):
        if ts <= target_ts:
            idx = i
        else:
            break

    next_idx = min(idx + 1, len(parsed_ts) - 1)
    span = parsed_ts[next_idx] - parsed_ts[idx]
    alpha = 0.0 if span <= 0 else max(0.0, min(1.0, (target_ts - parsed_ts[idx]) / span))

    def interp(arr: list, i0: int, i1: int) -> float:
        v0 = float(arr[i0]) if i0 < len(arr) and arr[i0] is not None else 0.0
        v1 = float(arr[i1]) if i1 < len(arr) and arr[i1] is not None else v0
        return v0 + alpha * (v1 - v0)

    wind_mph = interp(winds, idx, next_idx)
    # Use rain if available; fallback to precipitation if rain is 0 and snow is 0
    rain_in_hr = interp(rains, idx, next_idx) if rains else interp(precips, idx, next_idx)
    snow_cm_hr = interp(snows, idx, next_idx)
    snow_in_hr = cm_to_inches(snow_cm_hr)

    return {
        "wind_mph": round(max(0.0, wind_mph), 2),
        "rain_in_hr": round(max(0.0, rain_in_hr), 3),
        "snow_in_hr": round(max(0.0, snow_in_hr), 3),
        "forecast_available": True,
    }


def get_checkpoint_weather(
    hourly: Optional[dict],
    eta_dt: datetime,
    departure_dt: datetime,
    horizon_hours: int = 48,
) -> Tuple[dict, List[dict]]:
    """
    Return (weather_at_eta, hourly_series_0_to_48h).
    """
    at_eta = _extract_at_timestamp(hourly, eta_dt)
    dep_utc = departure_dt.astimezone(timezone.utc) if departure_dt.tzinfo else departure_dt.replace(tzinfo=timezone.utc)

    timeline: List[dict] = []
    for h in range(0, horizon_hours + 1):
        slot_dt = dep_utc + timedelta(hours=h)
        w = _extract_at_timestamp(hourly, slot_dt)
        timeline.append(
            {
                "hour_offset": h,
                "wind_mph": w["wind_mph"],
                "rain_in_hr": w["rain_in_hr"],
                "snow_in_hr": w["snow_in_hr"],
            }
        )

    return at_eta, timeline
