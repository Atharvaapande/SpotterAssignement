RISK_LOW = "LOW"
RISK_MODERATE = "MODERATE"
RISK_HIGH = "HIGH"
RISK_SEVERE = "SEVERE"
RISK_NO_TRAVEL = "NO_TRAVEL"

RISK_SCORES = {
    RISK_LOW: 0,
    RISK_MODERATE: 1,
    RISK_HIGH: 2,
    RISK_SEVERE: 3,
    RISK_NO_TRAVEL: 4,
}


def classify_wind(speed_mph: float) -> str:
    """Wind thresholds (mph): <25 Low, 25-34 Mod, 35-44 High, 45-54 Severe, >=55 No Travel."""
    if speed_mph >= 55:
        return RISK_NO_TRAVEL
    if speed_mph >= 45:
        return RISK_SEVERE
    if speed_mph >= 35:
        return RISK_HIGH
    if speed_mph >= 25:
        return RISK_MODERATE
    return RISK_LOW


def classify_rain(rate_in_hr: float) -> str:
    """Rain thresholds (in/hr): <0.10 Low, 0.10-0.25 Mod, 0.25-0.50 High, 0.50-1.00 Severe, >1.00 No Travel."""
    if rate_in_hr > 1.00:
        return RISK_NO_TRAVEL
    if rate_in_hr >= 0.50:
        return RISK_SEVERE
    if rate_in_hr >= 0.25:
        return RISK_HIGH
    if rate_in_hr >= 0.10:
        return RISK_MODERATE
    return RISK_LOW


def classify_snow(rate_in_hr: float) -> str:
    """Snow thresholds (in/hr): <0.5 Low, 0.5-1.0 Mod, 1.0-2.0 High, 2.0-3.0 Severe, >3.0 No Travel."""
    if rate_in_hr > 3.0:
        return RISK_NO_TRAVEL
    if rate_in_hr >= 2.0:
        return RISK_SEVERE
    if rate_in_hr >= 1.0:
        return RISK_HIGH
    if rate_in_hr >= 0.5:
        return RISK_MODERATE
    return RISK_LOW
