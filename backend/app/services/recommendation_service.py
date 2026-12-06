from datetime import datetime, timezone
from app.services.twin_service import build_digital_twin


def generate_recommendation(latitude, longitude):

    twin = build_digital_twin(latitude, longitude)

    if twin is None:
        return None

    sensors = twin["physical_farm"]
    forecast = twin["weather_forecast"]

    moisture = sensors["soil_moisture"]
    temperature = sensors["temperature"]
    humidity = sensors["humidity"]

    rain_probability = forecast[
        "precipitation_probability_max"
    ][0]

    expected_rainfall = forecast[
        "precipitation_sum"
    ][0]

    # Check sensor freshness
    try:
        timestamp = datetime.fromisoformat(
            sensors["timestamp"].replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)

        age = (
            datetime.now(timezone.utc) - timestamp
        ).total_seconds()

        stale = age > 120 or age < 0

    except (ValueError, TypeError, KeyError):
        stale = True

    alerts = []

    if stale:
        action = "CHECK_SENSOR"
        message = "Sensor readings are outdated."

    elif moisture is None:
        action = "CHECK_SENSOR"
        message = "Soil moisture data is unavailable."

    elif rain_probability is None or expected_rainfall is None:
        action = "CHECK_WEATHER"
        message = "Weather forecast is unavailable."

    elif moisture < 30:

        if rain_probability >= 70 and expected_rainfall >= 5:
            action = "MONITOR_RAIN"
            message = (
                "Low relative moisture, but rainfall is "
                "expected. Monitor soil conditions."
            )

        else:
            action = "CONSIDER_IRRIGATION"
            message = (
                "Low relative moisture and limited expected "
                "rainfall. Check irrigation requirements."
            )

    elif moisture > 80:
        action = "AVOID_IRRIGATION"
        message = "Relative soil moisture is high."

    else:
        action = "MONITOR"
        message = "Relative soil moisture is within demo limits."

    if not stale:

        if temperature is not None and temperature > 35:
            alerts.append("High temperature detected.")

        if humidity is not None and humidity < 30:
            alerts.append("Low atmospheric humidity detected.")

    return {
        "action": action,
        "recommendation": message,
        "soil_moisture": moisture,
        "temperature": temperature,
        "humidity": humidity,
        "rain_probability": rain_probability,
        "expected_rainfall_mm": expected_rainfall,
        "forecast_date": forecast["time"][0],
        "alerts": alerts,
        "sensor_stale": stale,
        "method": "rule_based",
        "status": "experimental",
        "ml_prediction": None,
        "ml_status": "Pending local calibration"
    }