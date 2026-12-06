import time
import json
import requests

from datetime import datetime, timezone

from app.database import get_connection, init_db
from app.services.weather_service import get_weather_data


# Farm location
LATITUDE = 17.6599
LONGITUDE = 75.9064

# Collect weather every 15 minutes
INTERVAL = 900


def collect_weather():

    data = get_weather_data(
        LATITUDE,
        LONGITUDE
    )

    current = data["current"]

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    # Preserve forecasts available at collection time
    hourly_forecast = json.dumps({
        "timezone": data["timezone"],
        "hourly": data["hourly"],
        "hourly_units": data["hourly_units"]
    })

    connection = get_connection()

    try:

        connection.execute("""
            INSERT INTO weather_readings (
                latitude,
                longitude,
                temperature,
                humidity,
                precipitation,
                wind_speed,
                weather_code,
                weather_timestamp,
                hourly_forecast,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            LATITUDE,
            LONGITUDE,
            current["temperature_2m"],
            current["relative_humidity_2m"],
            current["precipitation"],
            current["wind_speed_10m"],
            current["weather_code"],
            current["time"],
            hourly_forecast,
            timestamp
        ))

        connection.commit()

        print("\nWeather successfully saved!")

        print("Temperature:",
              current["temperature_2m"], "C")

        print("Humidity:",
              current["relative_humidity_2m"], "%")

        print("Precipitation:",
              current["precipitation"], "mm")

        print("Collection time:", timestamp)

    finally:

        connection.close()


if __name__ == "__main__":

    init_db()

    print("=" * 45)
    print("AGRI-TWIN AUTOMATIC WEATHER COLLECTOR")
    print("=" * 45)

    try:

        while True:

            try:

                collect_weather()

                print(
                    "Next collection in 15 minutes."
                )

            except requests.RequestException as e:

                print("Weather API error:", e)

            except Exception as e:

                print("Collection error:", e)

            time.sleep(INTERVAL)

    except KeyboardInterrupt:

        print("\nWeather collector stopped.")