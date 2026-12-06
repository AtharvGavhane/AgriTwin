from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from app.config import require_sensor_key, CLOUD_MODE

from app.database import get_connection

from app.schemas import (
    SensorReadingCreate,
    SensorReadingResponse
)


router = APIRouter(
    prefix="/api/sensors",
    tags=["Sensor Monitoring"]
)


# Store new sensor readings
@router.post(
    "/readings",
    response_model=SensorReadingResponse,
    dependencies=[Depends(require_sensor_key)]
)
def create_reading(data: SensorReadingCreate):

    if all(
        value is None
        for value in [
            data.temperature,
            data.humidity,
            data.soil_moisture,
            data.soil_moisture_raw
        ]
    ):

        raise HTTPException(
            status_code=400,
            detail="No sensor readings provided."
        )

    timestamp = data.timestamp or datetime.now(
        timezone.utc
    )

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(
            tzinfo=timezone.utc
        )

    timestamp = timestamp.astimezone(timezone.utc)
    if CLOUD_MODE and abs((timestamp - datetime.now(timezone.utc)).total_seconds()) > 300:
        raise HTTPException(status_code=422, detail="Cloud reading timestamp must be within five minutes of server time.")
    timestamp = timestamp.isoformat()

    connection = get_connection()

    try:

        cursor = connection.execute("""
            INSERT INTO sensor_readings (
                temperature,
                humidity,
                soil_moisture,
                soil_moisture_raw,
                calibration_version,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data.temperature,
            data.humidity,
            data.soil_moisture,
            data.soil_moisture_raw,
            data.calibration_version,
            timestamp
        ))

        connection.commit()

        row = connection.execute("""
            SELECT *
            FROM sensor_readings
            WHERE id = ?
        """, (cursor.lastrowid,)).fetchone()

        return dict(row)

    finally:

        connection.close()


# Retrieve latest reading
@router.get(
    "/latest",
    response_model=SensorReadingResponse
)
def get_latest_reading():

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT *
            FROM sensor_readings
            ORDER BY timestamp DESC, id DESC
            LIMIT 1
        """).fetchone()

        if row is None:

            raise HTTPException(
                status_code=404,
                detail="No sensor readings available."
            )

        return dict(row)

    finally:

        connection.close()


# Retrieve historical readings
@router.get(
    "/history",
    response_model=list[SensorReadingResponse]
)
def get_history(
    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    )
):

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT *
            FROM sensor_readings
            ORDER BY timestamp DESC, id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        connection.close()
