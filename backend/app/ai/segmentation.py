"""
SAM 2 (Segment Anything Model 2) integration for precise zone masks.
Refines detector bounding boxes into pixel-accurate masks; uses mask centroid and area for placement.
"""
from pathlib import Path
from typing import List, Optional

import numpy as np

from app.models.schemas import ZoneDetection

_sam2_predictor = None

# HuggingFace model id (small = faster, less VRAM)
SAM2_MODEL_ID = "facebook/sam2-hiera-small"


def _load_sam2():
    """Lazy-load SAM 2 image predictor. Returns None if not installed."""
    global _sam2_predictor
    if _sam2_predictor is not None:
        return _sam2_predictor
    try:
        from sam2.sam2_image_predictor import SAM2ImagePredictor
        _sam2_predictor = SAM2ImagePredictor.from_pretrained(SAM2_MODEL_ID)
        return _sam2_predictor
    except Exception:
        _sam2_predictor = False
        return False


def refine_zones_with_sam2(
    image_path: str | Path,
    zones: List[ZoneDetection],
    image_array: Optional[np.ndarray] = None,
) -> List[ZoneDetection]:
    """
    Refine each zone's bbox with SAM 2 to get a precise mask; update zone with
    mask-derived centroid and area. Returns new ZoneDetection list (same length or fewer if SAM fails for some).
    """
    predictor = _load_sam2()
    if predictor is False:
        return zones

    path = Path(image_path)
    if image_array is None:
        try:
            from PIL import Image
            img = np.array(Image.open(path).convert("RGB"))
        except Exception:
            return zones
    else:
        img = image_array
    h, w = img.shape[:2]

    try:
        predictor.set_image(img)
    except Exception:
        return zones

    refined: List[ZoneDetection] = []
    for z in zones:
        x1, y1, x2, y2 = z.bbox
        # SAM 2 expects box in XYXY; we have normalized 0-1
        box = np.array([x1 * w, y1 * h, x2 * w, y2 * h], dtype=np.float32)
        # Clamp to image
        box[0] = max(0, min(w - 1, box[0]))
        box[2] = max(0, min(w, box[2]))
        box[1] = max(0, min(h - 1, box[1]))
        box[3] = max(0, min(h, box[3]))
        if box[2] - box[0] < 2 or box[3] - box[1] < 2:
            refined.append(z)
            continue
        try:
            masks, iou_pred, _ = predictor.predict(
                box=box,
                multimask_output=False,
                normalize_coords=False,
            )
            mask = masks[0]  # HxW bool
            if not np.any(mask):
                refined.append(z)
                continue
            # Centroid and area from mask
            ys, xs = np.where(mask)
            if len(xs) == 0:
                refined.append(z)
                continue
            cx = float(np.mean(xs)) / w
            cy = float(np.mean(ys)) / h
            area_px = len(xs)
            area_m2 = (area_px / (h * w)) * 100.0  # rough proxy
            length_m = z.length_m
            if z.zone_type in ("pathway", "wall") and area_m2 > 0:
                length_m = round((area_m2 ** 0.5) * 2.5, 2)  # approximate length from area
            refined.append(ZoneDetection(
                zone_type=z.zone_type,
                confidence=z.confidence,
                bbox=[max(0, cx - 0.05), max(0, cy - 0.05), min(1, cx + 0.05), min(1, cy + 0.05)],
                area_m2=round(area_m2, 2),
                length_m=length_m,
            ))
        except Exception:
            refined.append(z)
    return refined
