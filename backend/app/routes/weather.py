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