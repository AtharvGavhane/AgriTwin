from pathlib import Path
from functools import lru_cache

import joblib
import pandas as pd
import numpy as np


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "ml_models"
    / "soil_moisture_model.joblib"
)


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(MODEL_PATH)


def predict_soil_moisture(input_data):

    artifact = load_model()

    model = artifact["model"]
    features = artifact["features"]

    missing = [
        feature for feature in features
        if feature not in input_data
    ]

    if missing:
        raise ValueError(f"Missing features: {missing}")

    df = pd.DataFrame([input_data])
    df = df[features].astype(float)

    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Invalid input values")

    if model is None:
        prediction = df[
            artifact["baseline_column"]
        ].iloc[0]
    else:
        prediction = model.predict(df)[0]

    if not np.isfinite(prediction):
        raise ValueError("Invalid model prediction")

    current = float(
        input_data["Volumetric_Moisture_Pct"]
    )

    predicted = float(prediction)

    return {
        "model": artifact["name"],
        "current_soil_moisture": round(current, 2),
        "predicted_soil_moisture": round(predicted, 2),
        "moisture_change": round(predicted - current, 2),
        "prediction_horizon_hours": artifact["horizon_hours"],
        "unit": artifact["target_unit"],
        "status": "experimental",
        "local_validation": False,
        "uses_weather_forecast": False,
        "warning": (
            "Experimental VWC prediction. "
            "Not validated against local ESP32 readings."
        )
    }


def demo_prediction():

    sample = {
        "Volumetric_Moisture_Pct": 15.0,
        "Atm_Temperature_C": 28.0,

        "Hour_sin": 0.0,
        "Hour_cos": -1.0,
        "Day_sin": 1.0,
        "Day_cos": 0.0,

        "moisture_lag_4": 15.2,
        "moisture_lag_24": 15.5,
        "moisture_lag_96": 16.0,

        "temp_lag_4": 27.0,
        "temp_lag_24": 24.0,
        "temp_lag_96": 29.0
    }

    result = predict_soil_moisture(sample)

    result["input_source"] = "demonstration_sample"
    result["live_prediction"] = False
    result["input_features"] = sample

    return result