from typing import List

from .classifier import (
    RISK_HIGH,
    RISK_LOW,
    RISK_MODERATE,
    RISK_NO_TRAVEL,
    RISK_SCORES,
    RISK_SEVERE,
    classify_rain,
    classify_snow,
    classify_wind,
)
from .load_rules import apply_load_rules


def calculate_checkpoint_risk(
    wind_mph: float,
    rain_in_hr: float,
    snow_in_hr: float,
    load_weight_lb: float,
) -> dict:
    """
    Classify wind, rain, and snow independently, apply load rules to wind,
    and return the highest individual severity as overall checkpoint risk.
    """
    base_wind_risk = classify_wind(wind_mph)
    wind_risk = apply_load_rules(wind_mph, load_weight_lb, base_wind_risk)
    rain_risk = classify_rain(rain_in_hr)
    snow_risk = classify_snow(snow_in_hr)

    overall = max(
        (wind_risk, rain_risk, snow_risk),
        key=lambda r: RISK_SCORES[r],
    )
    return {
        "risk": overall,
        "score": RISK_SCORES[overall],
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "load_rule_applied": wind_risk != base_wind_risk,
    }


def _segment_weights(checkpoints: List[dict], total_distance_miles: float) -> List[float]:
    """Assign Voronoi midpoint distance weights along the route summing to total_distance_miles."""
    n = len(checkpoints)
    if n == 0:
        return []
    if n == 1:
        return [max(0.0, total_distance_miles)]

    dists = [float(cp["distance_miles"]) for cp in checkpoints]
    weights: List[float] = []
    for i in range(n):
        if i == 0:
            w = (dists[1] - dists[0]) / 2.0
        elif i == n - 1:
            w = max(0.0, total_distance_miles - (dists[n - 1] + dists[n - 2]) / 2.0)
        else:
            w = (dists[i + 1] - dists[i - 1]) / 2.0
        weights.append(max(0.0, w))
    return weights


def calculate_route_metrics(checkpoints: List[dict], total_distance_miles: float) -> dict:
    """
    Aggregate distance-weighted risk exposure and average risk across a route's checkpoints.
    """
    if not checkpoints:
        return {
            "severe_miles": 0.0,
            "high_miles": 0.0,
            "no_travel_miles": 0.0,
            "moderate_miles": 0.0,
            "low_miles": 0.0,
            "average_risk": 0.0,
            "overall_risk": RISK_LOW,
        }

    weights = _segment_weights(checkpoints, total_distance_miles)
    totals = {
        RISK_LOW: 0.0,
        RISK_MODERATE: 0.0,
        RISK_HIGH: 0.0,
        RISK_SEVERE: 0.0,
        RISK_NO_TRAVEL: 0.0,
    }
    weighted_score_sum = 0.0
    total_weight = sum(weights)

    max_risk = RISK_LOW
    for cp, w in zip(checkpoints, weights):
        risk = cp["risk"]
        totals[risk] += w
        weighted_score_sum += RISK_SCORES[risk] * w
        if RISK_SCORES[risk] > RISK_SCORES[max_risk]:
            max_risk = risk

    avg_risk = round(weighted_score_sum / total_weight, 3) if total_weight > 0 else 0.0

    return {
        "severe_miles": round(totals[RISK_SEVERE], 2),
        "high_miles": round(totals[RISK_HIGH], 2),
        "no_travel_miles": round(totals[RISK_NO_TRAVEL], 2),
        "moderate_miles": round(totals[RISK_MODERATE], 2),
        "low_miles": round(totals[RISK_LOW], 2),
        "average_risk": avg_risk,
        "overall_risk": max_risk,
    }
