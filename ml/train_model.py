from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "datasets/raw/kolkata_unified_dataset.csv"
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)
df = pd.read_csv(DATA)
df["Timestamp"] = pd.to_datetime(df["Timestamp"])
df = df.sort_values(["Farm_ID", "Timestamp"]).reset_index(drop=True)
g = df.groupby("Farm_ID")
df["target"] = g["Volumetric_Moisture_Pct"].shift(-96)
df["target_time"] = g["Timestamp"].shift(-96)
for lag in [4, 24, 96]:
    df[f"moisture_lag_{lag}"] = g["Volumetric_Moisture_Pct"].shift(lag)
    df[f"temp_lag_{lag}"] = g["Atm_Temperature_C"].shift(lag)
features = ["Volumetric_Moisture_Pct", "Atm_Temperature_C",
            "Hour_sin", "Hour_cos", "Day_sin", "Day_cos"]
features += [f"{kind}_lag_{lag}" for kind in ["moisture", "temp"] for lag in [4, 24, 96]]
df = df.dropna(subset=features + ["target", "target_time"])
df = df[df["target_time"] - df["Timestamp"] == pd.Timedelta(hours=24)]
# No training label may cross into validation or test period.
val_start = pd.Timestamp("2025-03-18")
test_start = pd.Timestamp("2025-04-04")
train = df[df.target_time < val_start]
val = df[(df.Timestamp >= val_start) & (df.target_time < test_start)]
test = df[df.Timestamp >= test_start]
print("Train, validation, test:", len(train), len(val), len(test))
models = {
    "Persistence": None,
    "Linear Regression": LinearRegression(),
    "Random Forest": RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1),
    "XGBoost": XGBRegressor(n_estimators=150, max_depth=4, learning_rate=0.05, random_state=42, n_jobs=2)
}
def predict(model, data):
    return data["Volumetric_Moisture_Pct"].to_numpy() if model is None else model.predict(data[features])
def metrics(y, p):
    return {"MAE": mean_absolute_error(y,p),
            "RMSE": np.sqrt(mean_squared_error(y,p)), "R2": r2_score(y,p)}
rows = []
for name, model in models.items():
    if model is not None:
        model.fit(train[features], train.target)
    rows.append({"Model":name, **metrics(val.target, predict(model,val))})
results = pd.DataFrame(rows).sort_values("MAE")
print("\nValidation results:\n", results.to_string(index=False))
winner = results.iloc[0]["Model"]
model = models[winner]
# Refit selected model using all eligible pre-test data.
fit_data = df[df.target_time < test_start]
if model is not None:
    model.fit(fit_data[features], fit_data.target)
print("\nSelected model:", winner)
print("Held-out test:", metrics(test.target, predict(model,test)))
joblib.dump({"model": model, "name":winner, "features":features,
             "horizon_hours":24, "target_unit":"percent VWC",
             "baseline_column":"Volumetric_Moisture_Pct"},
            MODELS / "soil_moisture_model.joblib")
results.to_csv(MODELS / "validation_metrics.csv", index=False)
print("Saved experimental model. Not validated for local ESP32 deployment.")
