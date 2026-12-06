import os
import sqlite3
from pathlib import Path


DATABASE_PATH = Path(
    os.environ.get(
        "AGRITWIN_DATABASE_PATH",
        str(
            Path(__file__).resolve().parent.parent
            / "agritwin.db"
        )
    )
)


def get_connection():

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    return connection


def init_db():

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = get_connection()

    try:

        # Create sensor table if it does not exist
        connection.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature REAL,
                humidity REAL,
                soil_moisture REAL,
                soil_moisture_raw INTEGER,
                calibration_version TEXT,
                timestamp TEXT NOT NULL
            )
        """)

                # Store historical weather snapshots
        connection.execute("""
            CREATE TABLE IF NOT EXISTS weather_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                temperature REAL,
                humidity REAL,
                precipitation REAL,
                wind_speed REAL,
                weather_code INTEGER,
                weather_timestamp TEXT,
                hourly_forecast TEXT,
                timestamp TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_weather_timestamp
            ON weather_readings(timestamp)
        """)

        # Check existing database columns
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(sensor_readings)"
            ).fetchall()
        }

        # Upgrade existing database safely
        if "soil_moisture_raw" not in columns:

            connection.execute("""
                ALTER TABLE sensor_readings
                ADD COLUMN soil_moisture_raw INTEGER
            """)

        if "calibration_version" not in columns:

            connection.execute("""
                ALTER TABLE sensor_readings
                ADD COLUMN calibration_version TEXT
            """)

        # Index for faster historical queries
        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sensor_timestamp
            ON sensor_readings(timestamp)
        """)

        connection.commit()

        print("AgriTwin database initialized successfully.")

    finally:

        connection.close()
