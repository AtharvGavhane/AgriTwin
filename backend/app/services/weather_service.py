import requests
from threading import Lock
from time import monotonic
from collections import OrderedDict

# Bounded five-minute cache shared by weather, twin and prediction routes.
_cache = OrderedDict()
_cache_lock = Lock()
_CACHE_SECONDS = 300
_CACHE_SIZE = 32


def get_weather_forecast(latitude, longitude):

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,

        # Current weather conditions
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m",
            "weather_code"
        ],

        # Hourly future predictions
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation_probability",
            "precipitation",
            "wind_speed_10m",
            "et0_fao_evapotranspiration",
            "weather_code"
        ],

        # Seven-day weather forecast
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
        cached = _cache.get(key)
        if cached and monotonic() - cached[0] < _CACHE_SECONDS:
            _cache.move_to_end(key)
            return cached[1]
    # Do not hold the lock during a network request.
    data = get_weather_forecast(*key)
    with _cache_lock:
        _cache[key] = (monotonic(), data)
        _cache.move_to_end(key)
        while len(_cache) > _CACHE_SIZE:
            _cache.popitem(last=False)
    return data
