"""Fetch hourly Open-Meteo conditions and accumulate tags for a daily note."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests


TIME_ZONE = ZoneInfo("Europe/London")
WEATHER_API = "https://api.open-meteo.com/v1/forecast"


def local_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.replace(tzinfo=TIME_ZONE) if parsed.tzinfo is None else parsed.astimezone(TIME_ZONE)


def tags_for_hour(weather_code: object, temperature: object) -> set[str]:
    tags: set[str] = set()
    try:
        code = int(weather_code)
    except (TypeError, ValueError):
        code = -1

    if code in {0, 1}:
        tags.add("Sunny")
    if code in {2, 3, 45, 48}:
        tags.add("Cloudy")
    if code in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}:
        tags.add("Rainy")
    if code in {71, 73, 75, 77, 85, 86}:
        tags.add("Snowy")

    if isinstance(temperature, (int, float)) and not isinstance(temperature, bool):
        if temperature <= 0:
            tags.add("Freezing")
        elif temperature < 10:
            tags.add("Cold")
        elif temperature >= 25:
            tags.add("Hot")
    return tags


def fetch_today_tags(day: date, latitude: float, longitude: float) -> set[str]:
    now = datetime.now(TIME_ZONE)
    response = requests.get(
        WEATHER_API,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "temperature_2m,weather_code",
            "timezone": str(TIME_ZONE),
            "past_days": 1,
            "forecast_days": 1,
            "temperature_unit": "celsius",
        },
        timeout=30,
    )
    response.raise_for_status()
    body = response.json()
    hourly = body.get("hourly") if isinstance(body, dict) else None
    if not isinstance(hourly, dict):
        raise RuntimeError("Open-Meteo response is missing hourly weather data")

    times = hourly.get("time", [])
    codes = hourly.get("weather_code", [])
    temperatures = hourly.get("temperature_2m", [])
    if not all(isinstance(values, list) for values in (times, codes, temperatures)):
        raise RuntimeError("Open-Meteo returned malformed hourly weather data")

    tags: set[str] = set()
    for index, value in enumerate(times):
        timestamp = local_timestamp(value)
        if timestamp is None or timestamp.date() != day or timestamp > now or index >= len(codes) or index >= len(temperatures):
            continue
        tags.update(tags_for_hour(codes[index], temperatures[index]))
    return tags


def sync_weather(day: date, latitude: float, longitude: float) -> list[str]:
    return sorted(fetch_today_tags(day, latitude, longitude))
