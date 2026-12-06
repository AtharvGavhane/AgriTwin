"""Runtime settings; secrets are supplied outside source control."""
import os
import secrets
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

CLOUD_MODE = os.getenv("AGRITWIN_CLOUD_MODE", "").lower() in {"1", "true", "yes"} or os.getenv("RENDER", "").lower() == "true"
SENSOR_API_KEY = os.getenv("AGRITWIN_SENSOR_API_KEY", "").strip()
if CLOUD_MODE and len(SENSOR_API_KEY) < 32:
    raise RuntimeError("Cloud mode requires AGRITWIN_SENSOR_API_KEY of at least 32 characters")

CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
for origin in os.getenv("AGRITWIN_CORS_ORIGINS", "").split(","):
    origin = origin.strip().rstrip("/")
    if origin and origin not in CORS_ORIGINS:
        if not origin.startswith("https://") or "*" in origin or "/" in origin[8:]:
            raise RuntimeError("Use exact HTTPS frontend origins, separated by commas")
        CORS_ORIGINS.append(origin)

key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_sensor_key(key: str | None = Security(key_header)):
    if SENSOR_API_KEY and not secrets.compare_digest((key or "").encode(), SENSOR_API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing sensor API key")
