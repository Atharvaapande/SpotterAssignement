from .classifier import RISK_NO_TRAVEL, RISK_SEVERE


def apply_load_rules(wind_speed_mph: float, load_weight_lb: float, base_wind_risk: str) -> str:
    """
    Apply truck load-weight wind safety rules:
    - >=55 mph -> No Travel for any load
    - 45-54 mph + >30,000 lb -> No Travel
    - 35-44 mph + >40,000 lb -> Severe
    """
    if wind_speed_mph >= 55:
        return RISK_NO_TRAVEL
    if 45 <= wind_speed_mph < 55 and load_weight_lb > 30000:
        return RISK_NO_TRAVEL
    if 35 <= wind_speed_mph < 45 and load_weight_lb > 40000:
        return RISK_SEVERE
    return base_wind_risk
