"""Cost estimate endpoint."""
from fastapi import APIRouter, HTTPException

from app.services.analysis import get_estimate

router = APIRouter()


@router.get("/{job_id}")
async def get_estimate_result(job_id: str):
    """Get cost estimate and breakdown for the analysis job."""
    result = await get_estimate(job_id)
    if not result:
        raise HTTPException(404, "Estimate not found")
    return result
