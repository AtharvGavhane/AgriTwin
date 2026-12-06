from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ml_service import (
    predict_soil_moisture,
    demo_prediction,
    load_model
)


router = APIRouter(
    prefix="/api/ml",
    tags=["Machine Learning"]
)


class PredictionInput(BaseModel):

    Volumetric_Moisture_Pct: float = Field(ge=0, le=100)
    Atm_Temperature_C: float = Field(ge=-40, le=80)

    Hour_sin: float = Field(ge=-1, le=1)
    Hour_cos: float = Field(ge=-1, le=1)

    Day_sin: float = Field(ge=-1, le=1)
    Day_cos: float = Field(ge=-1, le=1)

    moisture_lag_4: float = Field(ge=0, le=100)
    moisture_lag_24: float = Field(ge=0, le=100)
    moisture_lag_96: float = Field(ge=0, le=100)

    temp_lag_4: float = Field(ge=-40, le=80)
    temp_lag_24: float = Field(ge=-40, le=80)
    temp_lag_96: float = Field(ge=-40, le=80)


@router.get("/status")
def ml_status():

    try:
        artifact = load_model()

        return {
            "available": True,
            "model": artifact["name"],
            "features": artifact["features"],
            "feature_count": len(artifact["features"]),
            "horizon_hours": artifact["horizon_hours"],
            "unit": artifact["target_unit"],
            "status": "experimental",
            "local_validation": False
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="ML model unavailable"
        )


@router.get("/demo")
def get_demo_prediction():

    try:
        return demo_prediction()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="ML prediction unavailable"
        )


@router.post("/predict")
def predict(data: PredictionInput):

    try:
        result = predict_soil_moisture(
            data.model_dump()
        )

        result["input_source"] = "user_supplied"
        result["live_prediction"] = False

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e)
        )

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="ML prediction unavailable"
        )