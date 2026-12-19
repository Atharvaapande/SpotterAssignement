from datetime import datetime, timezone
from typing import Tuple
import requests
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from recommendations.ranking import recommend_route
from risk_engine.calculator import calculate_checkpoint_risk, calculate_route_metrics
from weather.checkpoints import generate_checkpoints
from weather.services import fetch_weather_for_points, get_checkpoint_weather

from .serializers import LocationInputSerializer, RouteAnalyzeRequestSerializer
from .services import fetch_three_routes, geocode_place


def _resolve_location(raw_value, field_name: str) -> Tuple[float, float, str]:
    if isinstance(raw_value, dict):
        ser = LocationInputSerializer(data=raw_value)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        label = d["label"] or f"{d['lat']:.4f}, {d['lon']:.4f}"
        return d["lat"], d["lon"], label

    if isinstance(raw_value, str) and raw_value.strip():
        matches = geocode_place(raw_value.strip(), limit=1)
        if not matches:
            raise ValueError(f"Could not geocode {field_name}: '{raw_value}'.")
        top = matches[0]
        return top["lat"], top["lon"], top["label"]

    raise ValueError(f"Invalid {field_name}. Provide a place name or {{lat, lon}}.")


@api_view(["GET"])
def health_check(request):
    return Response({"status": "ok"})


@api_view(["GET"])
def geocode_view(request):
    query = request.query_params.get("q", "").strip()
    if len(query) < 2:
        return Response({"results": []})
    return Response({"results": geocode_place(query, limit=5)})


@api_view(["POST"])
def analyze_routes(request):
    serializer = RouteAnalyzeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        o_lat, o_lon, o_label = _resolve_location(data["origin"], "origin")
        d_lat, d_lon, d_label = _resolve_location(data["destination"], "destination")
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    departure_dt: datetime = data["departure_time"]
    if departure_dt.tzinfo is None:
        departure_dt = departure_dt.replace(tzinfo=timezone.utc)
    else:
        departure_dt = departure_dt.astimezone(timezone.utc)

    load_weight_lb = float(data["load_weight_lb"])
    interval_miles = int(data["checkpoint_interval_miles"])

    try:
        routes = fetch_three_routes((o_lat, o_lon), (d_lat, d_lon))
    except requests.RequestException as exc:
        return Response(
            {"detail": f"Routing service unavailable: {exc}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    if not routes:
        return Response(
            {"detail": "No driving routes found between the selected locations."},
            status=status.HTTP_404_NOT_FOUND,
        )

    # Generate checkpoints for each route
    all_points = []
    for route in routes:
        coords = route["geometry"]["coordinates"]
        checkpoints = generate_checkpoints(
            coordinates_lon_lat=coords,
            total_duration_seconds=route["duration_seconds"],
            departure_dt=departure_dt,
            interval_miles=interval_miles,
            segment_durations_seconds=route.pop("segment_durations", None) or None,
        )
        route["checkpoints"] = checkpoints
        for cp in checkpoints:
            all_points.append((cp["latitude"], cp["longitude"]))

    # Batch-fetch weather for all checkpoints across all routes
    weather_map = fetch_weather_for_points(all_points, departure_dt, horizon_hours=48)

    for route in routes:
        enriched_checkpoints = []
        for cp in route["checkpoints"]:
            key = (round(cp["latitude"], 2), round(cp["longitude"], 2))
            hourly = weather_map.get(key)
            eta_dt = datetime.fromisoformat(cp["eta"])

            at_eta, timeline = get_checkpoint_weather(hourly, eta_dt, departure_dt, horizon_hours=48)
            risk_info = calculate_checkpoint_risk(
                wind_mph=at_eta["wind_mph"],
                rain_in_hr=at_eta["rain_in_hr"],
                snow_in_hr=at_eta["snow_in_hr"],
                load_weight_lb=load_weight_lb,
            )

            # Enrich 0-48h timeline with load-aware risk score for smooth frontend slider/heatmap
            forecast_slots = []
            for slot in timeline:
                slot_risk = calculate_checkpoint_risk(
                    wind_mph=slot["wind_mph"],
                    rain_in_hr=slot["rain_in_hr"],
                    snow_in_hr=slot["snow_in_hr"],
                    load_weight_lb=load_weight_lb,
                )
                forecast_slots.append(
                    {
                        "h": slot["hour_offset"],
                        "w": slot["wind_mph"],
                        "r": slot["rain_in_hr"],
                        "s": slot["snow_in_hr"],
                        "risk": slot_risk["risk"],
                        "score": slot_risk["score"],
                    }
                )

            enriched_checkpoints.append(
                {
                    "distance_miles": cp["distance_miles"],
                    "latitude": cp["latitude"],
                    "longitude": cp["longitude"],
                    "eta": cp["eta"],
                    "weather": {
                        "wind_mph": at_eta["wind_mph"],
                        "rain_in_hr": at_eta["rain_in_hr"],
                        "snow_in_hr": at_eta["snow_in_hr"],
                        "forecast_available": at_eta["forecast_available"],
                    },
                    "risk": risk_info["risk"],
                    "risk_score": risk_info["score"],
                    "wind_risk": risk_info["wind_risk"],
                    "rain_risk": risk_info["rain_risk"],
                    "snow_risk": risk_info["snow_risk"],
                    "load_rule_applied": risk_info["load_rule_applied"],
                    "forecast_48h": forecast_slots,
                }
            )

        route["checkpoints"] = enriched_checkpoints
        metrics = calculate_route_metrics(enriched_checkpoints, route["distance_miles"])
        route.update(metrics)

    recommended_id = recommend_route(routes)

    return Response(
        {
            "origin": {"label": o_label, "lat": o_lat, "lon": o_lon},
            "destination": {"label": d_label, "lat": d_lat, "lon": d_lon},
            "departure_time": departure_dt.isoformat(),
            "load_weight_lb": load_weight_lb,
            "checkpoint_interval_miles": interval_miles,
            "recommended_route_id": recommended_id,
            "has_safe_route": recommended_id is not None,
            "routes": routes,
        }
    )
