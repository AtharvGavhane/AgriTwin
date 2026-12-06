from fastapi import APIRouter, HTTPException, Query
import requests

from app.services.weather_service import get_weather_data


router = APIRouter(
    prefix="/api/weather",
    tags=["Weather Forecasting"]
)


@router.get("/forecast")
def weather_forecast(
    latitude: float = Query(
        default=17.6599, ge=-90, le=90
    ),
    longitude: float = Query(
        default=75.9064, ge=-180, le=180
    )
):

    try:
        data = get_weather_data(latitude, longitude)

        if "hourly" not in data:
            raise HTTPException(
                status_code=502,
                detail="Hourly forecast missing from weather service."
            )

        return {
            "location": {
                "latitude": data["latitude"],
                "longitude": data["longitude"],
                "timezone": data["timezone"]
            },

            # Current weather
            "current": data["current"],
            "current_units": data["current_units"],

            # Hourly predictions
            "hourly": data["hourly"],
            "hourly_units": data["hourly_units"],

            # Seven-day forecast
            "forecast": data["daily"],
            "forecast_units": data["daily_units"]
        }

    except requests.RequestException as e:
        raise HTTPException(
            status_code=502,
            detail=f"Weather service unavailable: {str(e)}"
        )


from fastapi import Depends
from app.config import require_sensor_key
from app.services.weather_service import save_synced_weather


@router.post(
    "/sync",
    dependencies=[Depends(require_sensor_key)]
)
def sync_weather(data: dict):

    required = [
        "latitude",
        "longitude",
        "timezone",
        "current",
        "current_units",
        "hourly",
        "hourly_units",
        "daily",
        "daily_units"
    ]

    if any(field not in data for field in required):
        raise HTTPException(
            status_code=422,
            detail="Incomplete weather forecast."
        )

    if data["latitude"] != 17.6599 or data["longitude"] != 75.9064:
        raise HTTPException(
            status_code=422,
            detail="Unsupported farm location."
        )

    if not isinstance(data["hourly"], dict) or not data["hourly"].get("time"):
        raise HTTPException(
            status_code=422,
            detail="Invalid hourly forecast."
        )

    return save_synced_weather(
        data["latitude"],
        data["longitude"],
        data
    )
