from fastapi import APIRouter, HTTPException, Query
import requests

from app.services.prediction_service import generate_prediction


router = APIRouter(
    prefix="/api/prediction",
    tags=["Predictive Digital Twin"]
)


@router.get("/analysis")
def prediction_analysis(

    latitude: float = Query(
        default=17.6599,
        ge=-90,
        le=90
    ),

    longitude: float = Query(
        default=75.9064,
        ge=-180,
        le=180
    )
):

    try:

        result = generate_prediction(
            latitude,
            longitude
        )

        if result is None:

            raise HTTPException(
                status_code=404,
                detail="No sensor readings available."
            )

        return result

    except requests.RequestException:

        raise HTTPException(
            status_code=502,
            detail="Weather forecast service unavailable."
        )

    except (ValueError, KeyError, IndexError):

        raise HTTPException(
            status_code=502,
            detail="Incomplete or invalid forecast data."
        )