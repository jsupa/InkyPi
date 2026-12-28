import logging
import re

logger = logging.getLogger(__name__)

def calculate_seconds(interval, unit):
    seconds = 5 * 60 # default to five minutes
    if unit == "minute":
        seconds = interval * 60
    elif unit == "hour":
        seconds = interval * 60 * 60
    elif unit == "day":
        seconds = interval * 60 * 60 * 24
    else:
        logger.warning(f"Unrecognized unit: {unit}, defaulting to 5 minutes")
    return seconds


def parse_refresh_settings(settings):
    """Validate form data and preserve the original single-time config format."""
    if not isinstance(settings, dict):
        raise ValueError("Invalid refresh settings")
    mode = settings.get("refreshType")
    if mode == "interval":
        unit = settings.get("unit")
        value = str(settings.get("interval", ""))
        if unit not in ("minute", "hour", "day") or not value.isdecimal() or int(value) < 1:
            raise ValueError("Choose a positive interval and a time unit")
        return {"interval": calculate_seconds(int(value), unit)}
    if mode != "scheduled":
        raise ValueError("Choose a refresh type")

    times = settings.get("refreshTimes", settings.get("refreshTime"))
    if isinstance(times, str):
        times = [times]
    if not isinstance(times, list) or not times:
        raise ValueError("Choose at least one daily time")
    for value in times:
        if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError("Use a valid time in HH:MM format")
    if len(set(times)) != len(times):
        raise ValueError("Each daily time must be different")
    return {"scheduled": times[0] if len(times) == 1 else sorted(times)}
