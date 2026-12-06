from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.config import CORS_ORIGINS

from app.routes import (
    sensors,
    weather,
    digital_twin,
    recommendation,
    prediction,
    ml
)

init_db()

app = FastAPI(
    title="AgriTwin API",
    description="Real-Time Predictive Agriculture Digital Twin",
    version="1.3.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(sensors.router)
app.include_router(weather.router)
app.include_router(digital_twin.router)
app.include_router(recommendation.router)
app.include_router(prediction.router)
app.include_router(ml.router)


@app.get("/")
def home():
    return {
        "project": "AgriTwin",
        "message": "AgriTwin Backend is running!"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
