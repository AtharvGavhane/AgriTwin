from datetime import datetime, timedelta, timezone
from statistics import mean
import math

from app.services.weather_service import get_weather_data
from app.services.twin_service import get_latest_sensor_data


IST = timezone(timedelta(hours=5, minutes=30))


def valid_values(values):
    return [
        float(value)
        for value in values
        if isinstance(value, (int, float))
        and math.isfinite(value)
    ]


def difference(future, current):

    if future is None or current is None:
        return None

    return round(future - current, 2)


def generate_prediction(latitude, longitude):

    # 1. Retrieve latest physical farm readings
    sensors = get_latest_sensor_data()

    if sensors is None:
        return None

    # 2. Retrieve weather forecasts
    weather = get_weather_data(latitude, longitude)

    hourly = weather["hourly"]

    now = datetime.now(IST)

    # 3. Select next 24 hourly forecasts
    indices = []

    for i, timestamp in enumerate(hourly["time"]):

        forecast_time = datetime.fromisoformat(timestamp)

        if forecast_time.tzinfo is None:
            forecast_time = forecast_time.replace(tzinfo=IST)

        if forecast_time > now:
            indices.append(i)

        if len(indices) == 24:
            break

    if len(indices) < 24:
        raise ValueError("Insufficient future weather data.")

    # 4. Extract forecast parameters
    def extract(key):

        return valid_values([
            hourly[key][i] for i in indices
        ])

    temperatures = extract("temperature_2m")
    humidities = extract("relative_humidity_2m")
    rain_probability = extract("precipitation_probability")
    rainfall = extract("precipitation")
    wind_speed = extract("wind_speed_10m")
    water_loss = extract("et0_fao_evapotranspiration")

    # Avoid treating missing forecasts as zero
    if not all(
        len(values) == 24
        for values in [
            temperatures,
            humidities,
            rain_probability,
            rainfall,
            wind_speed,
            water_loss
        ]
    ):
        raise ValueError("Incomplete hourly weather data.")

    # 5. Current physical conditions
    current_temperature = sensors["temperature"]
    current_humidity = sensors["humidity"]
    current_moisture = sensors["soil_moisture"]

    # 6. Future environmental conditions
    future = {
        "temperature_min": round(min(temperatures), 2),
        "temperature_max": round(max(temperatures), 2),
        "temperature_average": round(mean(temperatures), 2),
        "temperature_end": round(temperatures[-1], 2),

        "humidity_min": round(min(humidities), 2),
        "humidity_max": round(max(humidities), 2),
        "humidity_average": round(mean(humidities), 2),
        "humidity_end": round(humidities[-1], 2),

        "rain_probability_max": max(rain_probability),
        "expected_rainfall_mm": round(sum(rainfall), 2),
        "wind_speed_average": round(mean(wind_speed), 2),
        "evapotranspiration_mm": round(sum(water_loss), 2),

        "predicted_soil_moisture": None,
        "ml_status": "Pending local calibration"
    }

    # 7. Compare current and future values
    comparison = {
        "temperature_change": difference(
            future["temperature_end"],
            current_temperature
        ),

        "humidity_change": difference(
            future["humidity_end"],
            current_humidity
        )
    }

    # 8. Check sensor freshness
    try:

        timestamp = datetime.fromisoformat(
            str(sensors["timestamp"]).replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(
                tzinfo=timezone.utc
            )

        age = (
            datetime.now(timezone.utc) - timestamp
        ).total_seconds()

        sensor_stale = age > 120 or age < 0

    except (ValueError, TypeError, KeyError):
        sensor_stale = True

    # 9. Analyze potential environmental risks
    risks = []

    if future["temperature_max"] >= 35:
        risks.append("HIGH_TEMPERATURE")

    if future["humidity_min"] <= 30:
        risks.append("LOW_HUMIDITY")

    if future["evapotranspiration_mm"] >= 5:
        risks.append("HIGH_EVAPOTRANSPIRATION")

    if future["expected_rainfall_mm"] >= 20:
        risks.append("HEAVY_RAIN")

    # 10. Generate future-aware recommendation
    if sensor_stale or current_moisture is None:

        action = "CHECK_SENSOR"

        recommendation = (
            "Sensor data is missing or outdated. "
            "Check the sensor connection."
        )

    elif current_moisture < 30:

        if (
            future["rain_probability_max"] >= 70
            and future["expected_rainfall_mm"] >= 5
        ):

            action = "MONITOR_RAIN"

            recommendation = (
                "Relative soil moisture is low, but rainfall "
                "is forecast within the next 24 hours. "
                "Monitor soil conditions before irrigating."
            )

        else:

            action = "CONSIDER_IRRIGATION"

            recommendation = (
                "Relative soil moisture is low and significant "
                "rainfall is not forecast. Verify soil conditions "
                "and consider irrigation."
            )

    elif current_moisture > 80:

        action = "AVOID_IRRIGATION"

        recommendation = (
            "Relative soil moisture is high. Check soil "
            "conditions before adding more water."
        )

    else:

        action = "MONITOR"

        recommendation = (
            "Relative soil moisture is within demonstration "
            "limits. Continue monitoring future conditions."
        )

    # 11. Prepare hourly data for frontend graphs
    hourly_predictions = []

    for i in indices:

        hourly_predictions.append({
            "time": hourly["time"][i],
            "temperature": hourly["temperature_2m"][i],
            "humidity": hourly["relative_humidity_2m"][i],
            "rain_probability":
                hourly["precipitation_probability"][i],
            "rainfall_mm": hourly["precipitation"][i],
            "evapotranspiration_mm":
                hourly["et0_fao_evapotranspiration"][i]
        })

    # 12. Final API response
    return {
        "project": "AgriTwin",
        "generated_at": now.isoformat(),

        "prediction_horizon_hours": 24,
        "forecast_start": hourly["time"][indices[0]],
        "forecast_end": hourly["time"][indices[-1]],

        "location": {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": "Asia/Kolkata"
        },

        "current": {
            "temperature": current_temperature,
            "humidity": current_humidity,
            "soil_moisture": current_moisture,
            "timestamp": sensors["timestamp"],
            "sensor_stale": sensor_stale
        },

        "future": future,
        "comparison": comparison,
        "hourly_predictions": hourly_predictions,

        "risks": risks,

        "final_recommendation": {
            "action": action,
            "message": recommendation,
            "method": "forecast_aware_rule_based",
            "status": "experimental"
        }
    }