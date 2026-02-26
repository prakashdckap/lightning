"""Analysis result endpoint."""
from fastapi import APIRouter, HTTPException

from app.services.analysis import get_analysis

router = APIRouter()


@router.get("/{job_id}")
async def get_analysis_result(job_id: str):
    """Get analysis result: zones, placements, preview URL, explanation."""
    result = await get_analysis(job_id)
    if not result:
        raise HTTPException(404, "Analysis not found")
    return result
