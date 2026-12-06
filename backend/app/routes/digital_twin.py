from fastapi import APIRouter, HTTPException, Query
import requests

from app.services.twin_service import build_digital_twin


router = APIRouter(
    prefix="/api/twin",
    tags=["Digital Twin"]
)


@router.get("/status")
def get_twin_status(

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

        twin = build_digital_twin(
            latitude,
            longitude
        )

        if twin is None:

            raise HTTPException(
                status_code=404,
                detail="No sensor readings available."
            )

        return twin

    except requests.RequestException:

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve weather data."
        )