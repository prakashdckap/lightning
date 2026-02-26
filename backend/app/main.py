"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api import analysis, estimate, upload
from app.config import get_settings
from app.models.database import init_db
from app.utils.storage import _upload_dir_path

logger = logging.getLogger(__name__)

# No-cache headers so deleted/updated files are not shown from browser cache
FILE_RESPONSE_HEADERS = {
    "Cache-Control": "no-cache, no-store, must-revalidate",
    "Pragma": "no-cache",
    "Expires": "0",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB and cleanup on shutdown."""
    await init_db()
    s = get_settings()
    logger.info("Pipeline flags: USE_SAM2=%s USE_INPAINTING=%s", s.use_sam2, s.use_inpainting)
    print(f"Pipeline flags: USE_SAM2={s.use_sam2} USE_INPAINTING={s.use_inpainting}")
    yield
    # Cleanup if needed


app = FastAPI(
    title="AI Landscape Lighting Designer API",
    description="Upload images, detect zones, recommend and place lighting products.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/upload", tags=["upload"])
app.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
app.include_router(estimate.router, prefix="/estimate", tags=["estimate"])

# Serve uploaded and preview images with no-cache so removed files stop showing
_upload_dir = _upload_dir_path()
_upload_dir.mkdir(parents=True, exist_ok=True)


@app.get("/files/{path:path}")
async def serve_file(path: str):
    """Serve files from upload dir with no-cache headers to avoid stale images after file removal."""
    if ".." in path or path.startswith("/"):
        raise HTTPException(status_code=400, detail="Invalid path")
    file_path = Path(_upload_dir) / path
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(
        file_path,
        media_type=None,
        headers=FILE_RESPONSE_HEADERS,
    )


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}
