"""File storage: local filesystem or S3."""
import os
import uuid
from pathlib import Path
from typing import BinaryIO, Union

from app.config import get_settings

settings = get_settings()


def _upload_dir_path() -> Path:
    """Resolve upload dir so it works regardless of process cwd."""
    p = Path(settings.upload_dir)
    if not p.is_absolute():
        # Default: backend/uploads when run from repo root or backend/
        base = Path(__file__).resolve().parent.parent.parent
        p = (base / settings.upload_dir).resolve()
    return p


def _local_path(key: str) -> Path:
    return _upload_dir_path() / key


def _ensure_upload_dir() -> None:
    _upload_dir_path().mkdir(parents=True, exist_ok=True)


def store_upload(file_data: Union[BinaryIO, bytes], extension: str = "jpg") -> str:
    """
    Store uploaded file and return a storage key/URL.
    With local storage, returns path relative to upload_dir.
    """
    key = f"{uuid.uuid4().hex}.{extension.lstrip('.')}"
    if settings.use_local_storage:
        _ensure_upload_dir()
        path = _local_path(key)
        data = file_data.read() if hasattr(file_data, "read") else file_data
        with open(path, "wb") as f:
            f.write(data)
        return key
    # S3: would use boto3 here
    raise NotImplementedError("S3 storage not implemented; set use_local_storage=True")


def get_public_url(key: str) -> str:
    """Return URL to access the stored file."""
    if settings.use_local_storage:
        # In production, serve via static route or CDN
        return f"/files/{key}"
    # return f"https://{settings.s3_bucket}.s3.{settings.s3_region}.amazonaws.com/{key}"
    return f"/files/{key}"


def get_local_path(key: str) -> Path:
    """Return local filesystem path for a key (for processing)."""
    return _local_path(key)
