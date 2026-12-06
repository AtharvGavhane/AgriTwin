from datetime import datetime, timezone

from app.database import get_connection
from app.services.weather_service import get_weather_data


def get_latest_sensor_data():

    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT *
            FROM sensor_readings
            ORDER BY timestamp DESC, id DESC
            LIMIT 1
        """).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def calculate_difference(local, weather):

    if local is None or weather is None:
        return None

    return round(local - weather, 2)


def build_digital_twin(latitude, longitude):

    # Get latest physical sensor data
    sensors = get_latest_sensor_data()

    if sensors is None:
        return None

    # Get weather forecast
    weather = get_weather_data(
        latitude,
        longitude
    )

    current = weather["current"]
    forecast = weather["daily"]

    # Compare physical and regional conditions
    temperature_difference = calculate_difference(
        sensors["temperature"],
        current["temperature_2m"]
    )

    humidity_difference = calculate_difference(
        sensors["humidity"],
        current["relative_humidity_2m"]
    )

    # Combined digital twin data
    return {

        "project": "AgriTwin",

        "location": {
            "latitude": latitude,
            "longitude": longitude
        },

        "physical_farm": sensors,

        "current_weather": current,

        "weather_forecast": forecast,

        "weather_units": {
            "current": weather["current_units"],
            "daily": weather["daily_units"]
        },

        "comparison": {
            "temperature_difference":
                temperature_difference,

            "humidity_difference":
                humidity_difference
        },

        "generated_at":
            datetime.now(timezone.utc).isoformat()
    }