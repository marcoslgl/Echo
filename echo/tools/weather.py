"""Weather tool with Open-Meteo (free and without an API key).

It makes two requests to the internet:
1. Geocoding: turns the city's name into coordinates.
2. Forecast: the current weather and the next days' at those coordinates.
Only the city's name is sent; nothing else about the user.
"""

import json
import urllib.parse
import urllib.request
from datetime import date
from functools import cache

from echo.config import load_config
from echo.dates import long_date
from echo.language import current, has, t
from echo.tools import DESCRIPTION_VALUES, tool

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Default city: the one in config.local.yaml.
DEFAULT_CITY = (load_config().get("location", {}).get("city") or "").strip()

# The texts of the WMO weather codes used by Open-Meteo are in echo/texts
# ("weather.code_N"): https://open-meteo.com/en/docs ("WMO Weather interpretation codes").


def _get_json(url: str, **parameters) -> dict:
    """Makes a GET request and returns the JSON answer as a dictionary."""
    address = url + "?" + urllib.parse.urlencode(parameters)
    with urllib.request.urlopen(address, timeout=10) as response:
        return json.load(response)


@cache  # the same city isn't looked up twice while Echo is open
def _coordinates(city: str, language: str) -> tuple[str, float, float] | None:
    """Official name, latitude and longitude of a city (or None if it doesn't exist)."""
    data = _get_json(GEOCODING_URL, name=city, count=1, language=language)
    results = data.get("results")
    if not results:
        return None
    place = results[0]
    return place["name"], place["latitude"], place["longitude"]


def describe(code: int) -> str:
    """The sky for a weather code, in the current language ("despejado"/"clear")."""
    key = f"weather.code_{code}"
    return t(key) if has(key) else t("weather.variable")


def day_label(iso_date: str, this_day: date) -> str:
    """'2026-10-03' -> 'mañana, sábado 3 de octubre'."""
    day = date.fromisoformat(iso_date)
    text = long_date(day)
    difference = (day - this_day).days
    if difference == 0:
        return f"{t('date.today')}, {text}"
    if difference == 1:
        return f"{t('date.tomorrow')}, {text}"
    return text


def forecast(city: str = "", days: int = 3) -> dict | str:
    """Asks Open-Meteo for the weather and returns it unformatted.

    Returns a dictionary {"place", "now", "daily"} or, if something doesn't add
    up, a text explaining the problem. The tool uses it (turning it into text
    for the model) and so does the /weather command (which draws it).
    """
    city = (city or "").strip() or DEFAULT_CITY
    if not city:
        return t("weather_tool.no_city")

    # The model sometimes sends the number as text ("2"): it's converted and
    # kept between 3 and 7.
    try:
        # At least 3 days: with only 1, the model once told today's weather
        # as if it were tomorrow's.
        days = max(3, min(int(days), 7))
    except (TypeError, ValueError):
        days = 3

    place = _coordinates(city, current())
    if place is None:
        return t("weather_tool.unknown_city", city=city)
    name, latitude, longitude = place

    data = _get_json(
        FORECAST_URL,
        latitude=latitude,
        longitude=longitude,
        current="temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        daily="weather_code,temperature_2m_max,temperature_2m_min,"
        "precipitation_probability_max",
        timezone="auto",  # hours and days in the city's time zone
        forecast_days=days,
    )
    return {"place": name, "now": data["current"], "daily": data["daily"]}


@tool
def get_weather(city: str = "", days: int = 1) -> str:
    """Gives the current weather and the forecast for the next days. Always use it when asked about the weather, the temperature, rain or whether it's cold or hot. From the result, tell ONLY the moment they ask about (now, today, tomorrow...), not every day.

    Args:
        city: The city they ask about. Leave it empty ("") if they don't say any{city}.
        days: Days of forecast (today, tomorrow and the day after are always given): up to 7 if they ask about another day of the week.
    """
    data = forecast(city, days)
    if isinstance(data, str):
        return data  # the text of the problem

    now = data["now"]
    lines = [
        t(
            "weather_tool.now",
            place=data["place"],
            sky=describe(now["weather_code"]),
            temperature=round(now["temperature_2m"]),
            feels=round(now["apparent_temperature"]),
            wind=round(now["wind_speed_10m"]),
        )
    ]

    daily = data["daily"]
    this_day = date.fromisoformat(daily["time"][0])
    for i, day in enumerate(daily["time"]):
        rain = daily["precipitation_probability_max"][i]
        lines.append(
            t(
                "weather_tool.day",
                day=day_label(day, this_day),
                sky=describe(daily["weather_code"][i]),
                low=round(daily["temperature_2m_min"][i]),
                high=round(daily["temperature_2m_max"][i]),
                rain=rain if rain is not None else 0,
            )
        )
    return "\n".join(lines)


# The model only sees the description: it's told the user's city so that it
# doesn't make one up (it once put "Madrid"). Read from the settings on startup.
DESCRIPTION_VALUES["city"] = lambda: (
    t("weather_tool.default_city", city=DEFAULT_CITY) if DEFAULT_CITY else ""
)
