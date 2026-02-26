"""Analysis pipeline: upload -> detect -> place -> preview -> cost -> explain."""
import uuid
from pathlib import Path
from typing import Any, BinaryIO, Optional, Union

BinaryIOOrBytes = Union[BinaryIO, bytes]

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.detector import run_zone_detection
from app.ai.placement import compute_placements
from app.ai.inpainting import generate_preview
from app.ai.segmentation import refine_zones_with_sam2
from app.ai.explanation import generate_explanation
from app.config import get_settings
from app.models.database_models import AnalysisJob
from app.models.database import AsyncSessionLocal
from app.models.schemas import AnalysisResponse, CostBreakdown, EstimateResponse
from app.utils.storage import store_upload, get_public_url, get_local_path

settings = get_settings()

# Cost formula: Total = (Product Price × Quantity) + Installation + Wiring per meter
INSTALLATION_PER_FIXTURE = settings.installation_cost_per_fixture
WIRING_PER_METER = settings.wiring_cost_per_meter


async def process_upload(
    file_data: BinaryIOOrBytes,
    filename: str,
    prompt: Optional[str] = None,
) -> str:
    """
    Store upload, create job, run pipeline in background (or sync for simplicity).
    Optional prompt guides preview style (e.g. inpainting). Returns job id.
    """
    ext = Path(filename).suffix or ".jpg"
    if ext.startswith("."):
        ext = ext[1:]
    key = store_upload(file_data, ext)
    original_url = get_public_url(key)
    job_id = uuid.uuid4().hex

    async with AsyncSessionLocal() as session:
        job = AnalysisJob(
            id=job_id,
            original_image_url=original_url,
            status="processing",
            prompt=prompt,
        )
        session.add(job)
        await session.commit()

    # Run pipeline (sync for simplicity; in production use background task)
    await _run_pipeline(job_id, key, ext, prompt=prompt)
    return job_id


async def _run_pipeline(
    job_id: str,
    image_key: str,
    ext: str,
    prompt: Optional[str] = None,
) -> None:
    """Detection -> placement -> preview -> cost -> explanation."""
    local_path = get_local_path(image_key)
    if not local_path.exists():
        await _set_job_failed(None, job_id, "Image file not found")
        return

    async with AsyncSessionLocal() as session:
        try:
            zones = run_zone_detection(local_path)
            sam2_used = False
            if settings.use_sam2:
                try:
                    zones = refine_zones_with_sam2(local_path, zones)
                    sam2_used = True
                except Exception:
                    pass
            zones_data = [z.model_dump() for z in zones]

            placements = await compute_placements(session, zones, image_width=1920, image_height=1080)
            if not placements:
                placements = []

            # Preview image (user prompt guides inpainting style when IC is used)
            preview_key = f"preview_{job_id}.{ext}"
            preview_path = get_local_path(preview_key)
            _preview_ok, ic_used = generate_preview(local_path, placements, preview_path, prompt=prompt)
            preview_url = get_public_url(preview_key)

            # Cost
            products_total = 0.0
            total_fixtures = 0
            line_items = []
            for p in placements:
                q = p["quantity"]
                price = p["product"]["price"]
                subtotal = price * q
                products_total += subtotal
                total_fixtures += q
                line_items.append({
                    "product": p["product"]["name"],
                    "quantity": q,
                    "unit_price": price,
                    "subtotal": subtotal,
                })
            installation_total = total_fixtures * INSTALLATION_PER_FIXTURE
            # Estimate wiring: ~2m per fixture
            wiring_meters = total_fixtures * 2
            wiring_total = wiring_meters * WIRING_PER_METER
            total = products_total + installation_total + wiring_total
            cost_breakdown = {
                "products_total": round(products_total, 2),
                "installation_total": round(installation_total, 2),
                "wiring_total": round(wiring_total, 2),
                "total": round(total, 2),
                "line_items": line_items,
            }

            explanation = generate_explanation(zones_data, placements, cost_breakdown)

            job = await session.get(AnalysisJob, job_id)
            if job:
                job.status = "completed"
                job.preview_image_url = preview_url
                job.zones = zones_data
                job.placements = placements
                job.explanation = explanation
                job.cost_breakdown = cost_breakdown
                job.total_cost = total
                job.error_message = None
                try:
                    job.sam2_used = sam2_used
                    job.ic_used = ic_used
                except Exception:
                    pass
            await session.commit()
        except Exception as e:
            await _set_job_failed(session, job_id, str(e))


async def _set_job_failed(
    session_or_none: Optional[AsyncSession], job_id: str, message: str
) -> None:
    async def update(s: AsyncSession) -> None:
        job = await s.get(AnalysisJob, job_id)
        if job:
            job.status = "failed"
            job.error_message = message
        await s.commit()

    if session_or_none is not None:
        await update(session_or_none)
    else:
        async with AsyncSessionLocal() as session:
            await update(session)


async def get_analysis(job_id: str) -> Optional[AnalysisResponse]:
    """Return analysis response for GET /analysis/{id}."""
    async with AsyncSessionLocal() as session:
        job = await session.get(AnalysisJob, job_id)
        if not job:
            return None
        from app.models.schemas import ZoneDetection, Placement, ProductOut
        zones = [ZoneDetection(**z) for z in (job.zones or [])]
        placements = []
        for p in (job.placements or []):
            prod = p.get("product", {})
            placements.append(Placement(
                zone_type=p.get("zone_type", ""),
                product=ProductOut(**prod),
                quantity=p.get("quantity", 1),
                position_px=p.get("position_px"),
                position_normalized=p.get("position_normalized"),
                score=p.get("score", 0),
                reasoning=p.get("reasoning"),
            ))
        return AnalysisResponse(
            id=job.id,
            status=job.status,
            original_image_url=job.original_image_url,
            preview_image_url=job.preview_image_url,
            prompt=getattr(job, "prompt", None),
            zones=zones,
            placements=placements,
            sam2_used=bool(getattr(job, "sam2_used", None) or False),
            ic_used=bool(getattr(job, "ic_used", None) or False),
            explanation=job.explanation,
            error_message=job.error_message,
        )


async def get_estimate(job_id: str) -> Optional[EstimateResponse]:
    """Return estimate response for GET /estimate/{id}."""
    async with AsyncSessionLocal() as session:
        job = await session.get(AnalysisJob, job_id)
        if not job or not job.cost_breakdown:
            return None
        cb = job.cost_breakdown
        breakdown = CostBreakdown(
            products_total=cb["products_total"],
            installation_total=cb["installation_total"],
            wiring_total=cb["wiring_total"],
            total=cb["total"],
            line_items=cb.get("line_items", []),
        )
        placements_summary = [
            {"zone_type": p.get("zone_type"), "product": p.get("product", {}).get("name"), "quantity": p.get("quantity")}
            for p in (job.placements or [])
        ]
        return EstimateResponse(
            id=job.id,
            cost_breakdown=breakdown,
            explanation=job.explanation,
            placements_summary=placements_summary,
        )
