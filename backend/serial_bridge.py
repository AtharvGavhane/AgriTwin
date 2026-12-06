"""USB sensor gateway: local storage first, optional asynchronous HTTPS upload."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from queue import Queue, Empty, Full
from threading import Thread
from urllib.parse import urlsplit

import serial
import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
SERIAL_PORT = os.getenv("AGRITWIN_SERIAL_PORT", "COM3")
BAUD_RATE = 115200
LOCAL_URL = "http://127.0.0.1:8000/api/sensors/readings"
LOCAL_KEY = os.getenv("AGRITWIN_LOCAL_SENSOR_API_KEY", "").strip()
CLOUD_BASE = os.getenv("AGRITWIN_CLOUD_API_URL", "").strip().rstrip("/")
CLOUD_KEY = os.getenv("AGRITWIN_CLOUD_SENSOR_API_KEY", "").strip()
CALIBRATION_VERSION = "v2_dry2255_wet1649"

# Keep only the latest unsent reading. The local database remains authoritative.
cloud_queue = Queue(maxsize=1)


def post_reading(session, url, data, key, timeout):
    response = session.post(url, json=data,
                            headers={"X-API-Key": key} if key else {},
                            timeout=timeout, allow_redirects=False)
    if not 200 <= response.status_code < 300:
        raise requests.HTTPError(f"HTTP {response.status_code}", response=response)


def cloud_worker():
    with requests.Session() as session:
        while True:
            data = cloud_queue.get()
            try:
                post_reading(session, CLOUD_BASE + "/api/sensors/readings", data, CLOUD_KEY, (5, 90))
                print("Cloud: saved", flush=True)
            except requests.RequestException as exc:
                print("Cloud upload failed; local collection continues:", type(exc).__name__,
                      exc.response.status_code if exc.response is not None else "network error", flush=True)
                time.sleep(10)
            finally:
                cloud_queue.task_done()


def enqueue_cloud(data):
    try:
        cloud_queue.put_nowait(data.copy())
    except Full:
        try:
            cloud_queue.get_nowait()
            cloud_queue.task_done()
        except Empty:
            pass
        cloud_queue.put_nowait(data.copy())


def cloud_config_valid():
    if not CLOUD_BASE:
        return False
    try:
        url = urlsplit(CLOUD_BASE)
        return (url.scheme == "https" and bool(url.hostname) and not url.username
                and not url.password and not url.query and not url.fragment
                and url.path in {"", "/"} and len(CLOUD_KEY) >= 32)
    except ValueError:
        return False


def run():
    cloud_enabled = cloud_config_valid()
    if CLOUD_BASE and not cloud_enabled:
        print("Cloud configuration invalid; local collection only.", flush=True)
    print("AGRITWIN SERIAL BRIDGE", flush=True)
    print("Cloud upload:", "enabled" if cloud_enabled else "disabled", flush=True)
    if cloud_enabled:
        Thread(target=cloud_worker, daemon=True).start()
    with requests.Session() as local_session:
        while True:
            try:
                with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as esp32:
                    time.sleep(2)
                    print("ESP32 connected successfully.", flush=True)
                    while True:
                        line = esp32.readline().decode("utf-8", errors="ignore").strip()
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(data, dict) or "error" in data:
                            continue
                        required = ("temperature", "humidity", "soil_moisture_raw", "soil_moisture")
                        if any(data.get(field) is None for field in required):
                            continue
                        data = {field: data[field] for field in required}
                        data["calibration_version"] = CALIBRATION_VERSION
                        data["timestamp"] = datetime.now(timezone.utc).isoformat()
                        print(f"Temperature: {data['temperature']} C | Humidity: {data['humidity']}% | Raw ADC: {data['soil_moisture_raw']} | Relative moisture: {data['soil_moisture']}%", flush=True)
                        try:
                            post_reading(local_session, LOCAL_URL, data, LOCAL_KEY, (3, 5))
                            print("Local: saved", flush=True)
                        except requests.RequestException as exc:
                            print("Local upload failed:", type(exc).__name__, exc.response.status_code if exc.response is not None else "network error", flush=True)
                        if cloud_enabled:
                            enqueue_cloud(data)
            except serial.SerialException as exc:
                print("Serial unavailable; reconnecting in 5 seconds:", exc, flush=True)
                time.sleep(5)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("Serial bridge stopped.", flush=True)
