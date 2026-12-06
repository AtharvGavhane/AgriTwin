
import os
import time
import requests

from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(
    Path(__file__).resolve().parent / ".env",
    override=True
)

LOCAL_URL = "http://127.0.0.1:8000/api/weather/forecast"

CLOUD_URL = os.getenv(
    "AGRITWIN_CLOUD_API_URL", ""
).strip().rstrip("/")

API_KEY = os.getenv(
    "AGRITWIN_CLOUD_SENSOR_API_KEY", ""
).strip()

INTERVAL = 900

if not CLOUD_URL.startswith("https://") or len(API_KEY) < 32:
    raise SystemExit("Invalid cloud configuration.")

print("=" * 45)
print("AGRITWIN CLOUD WEATHER SYNCHRONIZATION")
print("=" * 45)

while True:

    try:

        response = requests.get(
            LOCAL_URL,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

        payload = {
            "latitude": 17.6599,
            "longitude": 75.9064,
            "timezone": data["location"]["timezone"],
            "current": data["current"],
            "current_units": data["current_units"],
            "hourly": data["hourly"],
            "hourly_units": data["hourly_units"],
            "daily": data["forecast"],
            "daily_units": data["forecast_units"]
        }

        upload = requests.post(
            CLOUD_URL + "/api/weather/sync",
            json=payload,
            headers={"X-API-Key": API_KEY},
            timeout=120,
            allow_redirects=False
        )

        if not 200 <= upload.status_code < 300:
            raise RuntimeError(
                f"Cloud upload HTTP {upload.status_code}"
            )

        print("Local weather: fetched", flush=True)
        print("Hourly forecasts:", len(payload["hourly"]["time"]), flush=True)
        print("Cloud weather: saved", flush=True)
        print("Sync time:", datetime.now(), flush=True)
        print("Next synchronization in 15 minutes.", flush=True)

        time.sleep(INTERVAL)

    except Exception as e:

        print("Weather synchronization error:", e, flush=True)
        print("Retrying in 60 seconds.", flush=True)

        time.sleep(60)
