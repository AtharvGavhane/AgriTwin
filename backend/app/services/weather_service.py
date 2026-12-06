
import requests
from threading import Lock
from time import monotonic
from collections import OrderedDict
from datetime import datetime, timezone

from app.config import CLOUD_MODE

_cache = OrderedDict()
_cache_lock = Lock()

_CACHE_SECONDS = 300
_CACHE_SIZE = 32

_synced_weather = {}
_SYNC_MAX_AGE = 3600


def save_synced_weather(latitude, longitude, data):
    key = (round(latitude, 4), round(longitude, 4))

    with _cache_lock:
        _synced_weather[key] = (
            monotonic(),
            data
        )

    return {
        "status": "saved",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


def get_weather_forecast(latitude, longitude):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,

        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m",
            "weather_code"
        ],

        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation_probability",
            "precipitation",
            "wind_speed_10m",
            "et0_fao_evapotranspiration",
            "weather_code"
        ],

        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "precipitation_probability_max",
            "et0_fao_evapotranspiration",
            "weather_code"
        ],

        "timezone": "Asia/Kolkata",
        "forecast_days": 7
    }

    response = requests.get(
        url,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    return response.json()


def get_weather_data(latitude, longitude):

    key = (round(latitude, 4), round(longitude, 4))

    with _cache_lock:

        if CLOUD_MODE:
            synced = _synced_weather.get(key)

            if synced and monotonic() - synced[0] < _SYNC_MAX_AGE:
                return synced[1]

            raise requests.RequestException(
                "Fresh synchronized weather forecast unavailable."
            )

        cached = _cache.get(key)

        if cached and monotonic() - cached[0] < _CACHE_SECONDS:
            _cache.move_to_end(key)
            return cached[1]

    data = get_weather_forecast(*key)

    with _cache_lock:
        _cache[key] = (monotonic(), data)
        _cache.move_to_end(key)

        while len(_cache) > _CACHE_SIZE:
            _cache.popitem(last=False)

    return data
