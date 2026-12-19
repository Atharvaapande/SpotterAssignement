from typing import List, Optional, Tuple


def route_sort_key(route: dict) -> Tuple[float, float, float, int]:
    """
    Strict lexicographical priority order:
    1. Fewest Severe miles
    2. Fewest High miles
    3. Lowest average risk
    4. Shortest travel time
    """
    return (
        float(route["severe_miles"]),
        float(route["high_miles"]),
        float(route["average_risk"]),
        int(route["duration_seconds"]),
    )


def recommend_route(routes: List[dict]) -> Optional[str]:
    """
    Rank routes and mark the safest route as recommended.
    Routes with no_travel_miles > 0 are excluded from recommendation.
    Returns the recommended route's id, or None if all routes have No Travel conditions.
    """
    for route in routes:
        route["is_recommended"] = False

    safe_routes = [r for r in routes if float(r.get("no_travel_miles", 0.0)) == 0.0]
    if not safe_routes:
        routes.sort(key=lambda r: (float(r.get("no_travel_miles", 0.0)), *route_sort_key(r)))
        return None

    best = min(safe_routes, key=route_sort_key)
    best["is_recommended"] = True
    routes.sort(key=lambda r: (0 if r["no_travel_miles"] == 0 else 1, float(r.get("no_travel_miles", 0.0)), *route_sort_key(r)))
    return best["id"]
