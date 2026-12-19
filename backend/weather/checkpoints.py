import math
from datetime import datetime, timedelta
from typing import List, Optional, Sequence, Tuple

EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two (lat, lon) points in miles."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(a)))


def generate_checkpoints(
    coordinates_lon_lat: Sequence[Sequence[float]],
    total_duration_seconds: float,
    departure_dt: datetime,
    interval_miles: int = 25,
    segment_durations_seconds: Optional[Sequence[float]] = None,
) -> List[dict]:
    """
    Sample checkpoints every `interval_miles` along a GeoJSON [lon, lat] polyline.
    Includes origin (0 mi) and destination (total_distance mi) checkpoints.
    Uses segment-level durations when available, falling back to proportional duration.
    """
    if not coordinates_lon_lat:
        return []

    if len(coordinates_lon_lat) == 1:
        lon, lat = coordinates_lon_lat[0]
        return [
            {
                "distance_miles": 0.0,
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "eta": departure_dt.isoformat(),
            }
        ]

    cum_dist = [0.0]
    cum_dur = [0.0]
    use_seg_dur = (
        segment_durations_seconds is not None
        and len(segment_durations_seconds) == len(coordinates_lon_lat) - 1
    )

    for i in range(1, len(coordinates_lon_lat)):
        lon1, lat1 = coordinates_lon_lat[i - 1]
        lon2, lat2 = coordinates_lon_lat[i]
        seg_miles = haversine_miles(lat1, lon1, lat2, lon2)
        cum_dist.append(cum_dist[-1] + seg_miles)
        if use_seg_dur:
            cum_dur.append(cum_dur[-1] + float(segment_durations_seconds[i - 1]))

    total_miles = cum_dist[-1]
    if total_miles <= 0:
        lon, lat = coordinates_lon_lat[0]
        return [
            {
                "distance_miles": 0.0,
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "eta": departure_dt.isoformat(),
            }
        ]

    targets: List[float] = []
    d = 0.0
    while d < total_miles:
        targets.append(d)
        d += interval_miles
    if not targets or (total_miles - targets[-1]) > 0.1:
        targets.append(total_miles)
    else:
        targets[-1] = total_miles

    checkpoints: List[dict] = []
    seg_idx = 0
    num_segs = len(cum_dist) - 1

    for target_mi in targets:
        while seg_idx < num_segs - 1 and cum_dist[seg_idx + 1] < target_mi:
            seg_idx += 1

        d_start = cum_dist[seg_idx]
        d_end = cum_dist[seg_idx + 1]
        seg_len = d_end - d_start
        t = 0.0 if seg_len <= 1e-9 else max(0.0, min(1.0, (target_mi - d_start) / seg_len))

        lon1, lat1 = coordinates_lon_lat[seg_idx]
        lon2, lat2 = coordinates_lon_lat[seg_idx + 1]
        lat = lat1 + t * (lat2 - lat1)
        lon = lon1 + t * (lon2 - lon1)

        if use_seg_dur and cum_dur[-1] > 0:
            elapsed_sec = cum_dur[seg_idx] + t * (cum_dur[seg_idx + 1] - cum_dur[seg_idx])
        else:
            elapsed_sec = total_duration_seconds * (target_mi / total_miles)

        eta_dt = departure_dt + timedelta(seconds=elapsed_sec)
        checkpoints.append(
            {
                "distance_miles": round(target_mi, 2),
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "eta": eta_dt.isoformat(),
            }
        )

    return checkpoints
