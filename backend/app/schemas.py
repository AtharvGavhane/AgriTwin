from datetime import datetime
from pydantic import BaseModel, Field


class SensorReadingCreate(BaseModel):

    temperature: float | None = Field(
        default=None, ge=-40, le=80
    )

    humidity: float | None = Field(
        default=None, ge=0, le=100
    )

    soil_moisture: float | None = Field(
        default=None, ge=0, le=100
    )

    soil_moisture_raw: int | None = Field(
        default=None, ge=0, le=4095
    )

    calibration_version: str | None = Field(
        default=None, max_length=50
    )

    timestamp: datetime | None = None


class SensorReadingResponse(BaseModel):

    id: int
    temperature: float | None
    humidity: float | None
    soil_moisture: float | None

    soil_moisture_raw: int | None = None
    calibration_version: str | None = None

    timestamp: datetime

    model_config = {
        "from_attributes": True
    }