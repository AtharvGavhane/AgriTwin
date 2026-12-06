from fastapi import APIRouter, HTTPException, Query
import requests

from app.services.recommendation_service import (
    generate_recommendation
)

router = APIRouter(
    prefix="/api/recommendation",
    tags=["Intelligent Recommendation"]
)


@router.get("/latest")
def get_recommendation(
    latitude: float = Query(
        default=17.6599, ge=-90, le=90
    ),
    longitude: float = Query(
        default=75.9064, ge=-180, le=180
    )
):

    try:
        result = generate_recommendation(
            latitude,
            longitude
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="No sensor data available."
            )

        return result

    except requests.RequestException:

        raise HTTPException(
            status_code=502,
            detail="Weather service unavailable."
        )