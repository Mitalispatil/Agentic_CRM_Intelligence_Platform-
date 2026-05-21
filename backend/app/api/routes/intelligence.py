"""External intelligence endpoint stub."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/intelligence/reputation")
async def reputation():
    return {
        "status": "not_configured",
        "message": "External intelligence module not yet implemented.",
        "g2_rating": None,
        "trustpilot_rating": None,
    }
