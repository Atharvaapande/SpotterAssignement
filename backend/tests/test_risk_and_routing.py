from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from django.test import SimpleTestCase
from rest_framework.test import APIClient

from recommendations.ranking import recommend_route
from risk_engine.calculator import calculate_checkpoint_risk, calculate_route_metrics
from risk_engine.classifier import (
    RISK_HIGH,
    RISK_LOW,
    RISK_MODERATE,
    RISK_NO_TRAVEL,
    RISK_SEVERE,
    classify_rain,
    classify_snow,
    classify_wind,
)
from risk_engine.load_rules import apply_load_rules
from weather.checkpoints import generate_checkpoints, haversine_miles


class RiskEngineTests(SimpleTestCase):
    def test_wind_thresholds(self):
        self.assertEqual(classify_wind(24.9), RISK_LOW)
        self.assertEqual(classify_wind(25.0), RISK_MODERATE)
        self.assertEqual(classify_wind(34.9), RISK_MODERATE)
        self.assertEqual(classify_wind(35.0), RISK_HIGH)
        self.assertEqual(classify_wind(44.9), RISK_HIGH)
        self.assertEqual(classify_wind(45.0), RISK_SEVERE)
        self.assertEqual(classify_wind(54.9), RISK_SEVERE)
        self.assertEqual(classify_wind(55.0), RISK_NO_TRAVEL)

    def test_rain_thresholds(self):
        self.assertEqual(classify_rain(0.09), RISK_LOW)
        self.assertEqual(classify_rain(0.10), RISK_MODERATE)
        self.assertEqual(classify_rain(0.25), RISK_HIGH)
        self.assertEqual(classify_rain(0.50), RISK_SEVERE)
        self.assertEqual(classify_rain(1.00), RISK_SEVERE)
        self.assertEqual(classify_rain(1.01), RISK_NO_TRAVEL)

    def test_snow_thresholds(self):
        self.assertEqual(classify_snow(0.49), RISK_LOW)
        self.assertEqual(classify_snow(0.50), RISK_MODERATE)
        self.assertEqual(classify_snow(1.00), RISK_HIGH)
        self.assertEqual(classify_snow(2.00), RISK_SEVERE)
        self.assertEqual(classify_snow(3.00), RISK_SEVERE)
        self.assertEqual(classify_snow(3.01), RISK_NO_TRAVEL)

    def test_load_rules(self):
        # 40 mph wind: High up to 40,000 lb; Severe above 40,000 lb
        self.assertEqual(apply_load_rules(40, 30000, RISK_HIGH), RISK_HIGH)
        self.assertEqual(apply_load_rules(40, 40000, RISK_HIGH), RISK_HIGH)
        self.assertEqual(apply_load_rules(40, 40001, RISK_SEVERE), RISK_SEVERE)

        # 50 mph wind: Severe up to 30,000 lb; No Travel above 30,000 lb
        self.assertEqual(apply_load_rules(50, 30000, RISK_SEVERE), RISK_SEVERE)
        self.assertEqual(apply_load_rules(50, 30001, RISK_NO_TRAVEL), RISK_NO_TRAVEL)

        # >=55 mph wind: No Travel for any load
        self.assertEqual(apply_load_rules(55, 0, RISK_NO_TRAVEL), RISK_NO_TRAVEL)

    def test_checkpoint_risk_takes_max_severity(self):
        res = calculate_checkpoint_risk(wind_mph=40, rain_in_hr=0.15, snow_in_hr=0.2, load_weight_lb=45000)
        self.assertEqual(res["wind_risk"], RISK_SEVERE)
        self.assertEqual(res["rain_risk"], RISK_MODERATE)
        self.assertEqual(res["snow_risk"], RISK_LOW)
        self.assertEqual(res["risk"], RISK_SEVERE)
        self.assertTrue(res["load_rule_applied"])


class CheckpointTests(SimpleTestCase):
    def test_generate_checkpoints_intervals_and_eta(self):
        # ~69 miles per degree of latitude
        coords = [[-74.0, 40.0], [-74.0, 41.0], [-74.0, 42.0]]
        dep = datetime(2026, 12, 20, 8, 0, 0, tzinfo=timezone.utc)
        total_miles = haversine_miles(40.0, -74.0, 42.0, -74.0)
        cps = generate_checkpoints(coords, total_duration_seconds=7200, departure_dt=dep, interval_miles=25)

        self.assertEqual(cps[0]["distance_miles"], 0.0)
        self.assertEqual(cps[1]["distance_miles"], 25.0)
        self.assertAlmostEqual(cps[-1]["distance_miles"], round(total_miles, 2), places=1)
        self.assertEqual(cps[0]["eta"], dep.isoformat())
        self.assertEqual(cps[-1]["eta"], (dep + timedelta(seconds=7200)).isoformat())

    def test_segment_duration_eta(self):
        coords = [[-74.0, 40.0], [-74.0, 41.0], [-74.0, 42.0]]
        dep = datetime(2026, 12, 20, 8, 0, 0, tzinfo=timezone.utc)
        # First half takes 1000s, second half takes 5000s
        cps = generate_checkpoints(
            coords,
            total_duration_seconds=6000,
            departure_dt=dep,
            interval_miles=50,
            segment_durations_seconds=[1000.0, 5000.0],
        )
        mid_eta = datetime.fromisoformat(cps[1]["eta"])
        self.assertLess((mid_eta - dep).total_seconds(), 2000)


class RecommendationTests(SimpleTestCase):
    def test_lexicographical_ranking_priority(self):
        routes = [
            {"id": "route_1", "severe_miles": 20, "high_miles": 10, "no_travel_miles": 0, "average_risk": 2.1, "duration_seconds": 14400},
            {"id": "route_2", "severe_miles": 0, "high_miles": 20, "no_travel_miles": 0, "average_risk": 1.8, "duration_seconds": 18000},
            {"id": "route_3", "severe_miles": 0, "high_miles": 5, "no_travel_miles": 0, "average_risk": 1.5, "duration_seconds": 19800},
        ]
        winner = recommend_route(routes)
        self.assertEqual(winner, "route_3")
        self.assertTrue(next(r for r in routes if r["id"] == "route_3")["is_recommended"])

    def test_all_no_travel_returns_none(self):
        routes = [
            {"id": "route_1", "severe_miles": 0, "high_miles": 0, "no_travel_miles": 10, "average_risk": 1.0, "duration_seconds": 10000},
            {"id": "route_2", "severe_miles": 0, "high_miles": 0, "no_travel_miles": 25, "average_risk": 2.0, "duration_seconds": 9000},
        ]
        winner = recommend_route(routes)
        self.assertIsNone(winner)
        self.assertFalse(any(r["is_recommended"] for r in routes))

    def test_route_metrics_distance_weighted(self):
        cps = [
            {"distance_miles": 0, "risk": RISK_LOW},
            {"distance_miles": 25, "risk": RISK_HIGH},
            {"distance_miles": 50, "risk": RISK_LOW},
        ]
        metrics = calculate_route_metrics(cps, 50.0)
        self.assertEqual(metrics["high_miles"], 25.0)
        self.assertEqual(metrics["low_miles"], 25.0)
        self.assertEqual(metrics["average_risk"], 1.0)


class ApiIntegrationTests(SimpleTestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_endpoint(self):
        resp = self.client.get("/api/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok"})

    @patch("routing.views.fetch_weather_for_points")
    @patch("routing.views.fetch_three_routes")
    def test_analyze_routes_endpoint(self, mock_routes, mock_weather):
        mock_routes.return_value = [
            {
                "id": "route_1",
                "name": "Route A",
                "summary": "I-95 N",
                "distance_miles": 69.0,
                "duration_seconds": 3600,
                "geometry": {"type": "LineString", "coordinates": [[-74.0, 40.0], [-74.0, 41.0]]},
                "segment_durations": [3600.0],
            },
            {
                "id": "route_2",
                "name": "Route B",
                "summary": "I-84 E",
                "distance_miles": 80.0,
                "duration_seconds": 4200,
                "geometry": {"type": "LineString", "coordinates": [[-74.0, 40.0], [-73.5, 40.5], [-74.0, 41.0]]},
                "segment_durations": [2100.0, 2100.0],
            },
        ]
        mock_weather.return_value = {}

        payload = {
            "origin": {"label": "Origin", "lat": 40.0, "lon": -74.0},
            "destination": {"label": "Dest", "lat": 41.0, "lon": -74.0},
            "departure_time": "2026-12-20T08:00:00Z",
            "load_weight_lb": 35000,
            "checkpoint_interval_miles": 25,
        }
        resp = self.client.post("/api/routes/analyze/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["recommended_route_id"], "route_1")
        self.assertEqual(len(body["routes"]), 2)
        self.assertGreaterEqual(len(body["routes"][0]["checkpoints"]), 2)
        self.assertEqual(len(body["routes"][0]["checkpoints"][0]["forecast_48h"]), 49)
