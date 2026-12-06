from pathlib import Path
import joblib
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent

MODEL_PATH = ROOT / "models" / "soil_moisture_model.joblib"

# Load trained model and metadata
artifact = joblib.load(MODEL_PATH)

model = artifact["model"]
features = artifact["features"]


def predict_soil_moisture(input_data):

    # Check required features
    missing = [
        feature for feature in features
        if feature not in input_data
    ]

    if missing:
        raise ValueError(f"Missing features: {missing}")

    # Prepare input in correct feature order
    df = pd.DataFrame([input_data])
    df = df[features].astype(float)

    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Invalid input values")

    # Generate prediction
    if model is None:
        prediction = df[artifact["baseline_column"]].iloc[0]
    else:
        prediction = model.predict(df)[0]

    return {
        "model": artifact["name"],
        "current_soil_moisture": round(
            float(input_data["Volumetric_Moisture_Pct"]), 2
        ),
        "predicted_soil_moisture": round(
            float(prediction), 2
        ),
        "prediction_horizon_hours": artifact["horizon_hours"],
        "unit": artifact["target_unit"],
        "status": "experimental"
    }


if __name__ == "__main__":

    # Example input for testing only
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

    print("\nAGRI-TWIN ML PREDICTION")
    print("=" * 40)

    for key, value in result.items():
        print(f"{key}: {value}")