METERS_PER_MILE = 1609.344
CM_PER_INCH = 2.54


def meters_to_miles(meters: float) -> float:
    return meters / METERS_PER_MILE


def cm_to_inches(cm: float) -> float:
    return max(0.0, cm) / CM_PER_INCH
