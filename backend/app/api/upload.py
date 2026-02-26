"""Upload image endpoint."""
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.services.analysis import process_upload

router = APIRouter()


@router.post("", status_code=202)
async def upload_image(
    file: UploadFile = File(...),
    prompt: Optional[str] = Form(None),
):
    """
    Upload an image of house/office/landscape. Optional prompt guides preview style (e.g. warm evening lighting).
    Returns job id for polling GET /analysis/{id} and GET /estimate/{id}.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "File must be an image (e.g. image/jpeg, image/png)")
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(400, f"Could not read file: {str(e)}")
    if not content:
        raise HTTPException(400, "File is empty")
    try:
        job_id = await process_upload(content, file.filename or "image.jpg", prompt=prompt or None)
        return {"job_id": job_id, "status": "processing"}
    except Exception as e:
        raise HTTPException(500, f"Upload failed: {str(e)}")
