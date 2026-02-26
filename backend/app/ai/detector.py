"""Zone detection using YOLOv8 (or fallback rule-based)."""
from pathlib import Path
from typing import List

from app.models.schemas import ZoneDetection

# Lazy import to avoid loading heavy models at startup
_yolo_model = None

ZONE_CLASSES = ["wall", "pathway", "garden", "tree", "entrance"]


def _load_yolo():
    global _yolo_model
    if _yolo_model is None:
        try:
            from ultralytics import YOLO
            # Use a COCO-style model; in production you'd use a custom-trained model
            # for landscape zones. Fallback: no model, use mock.
            _yolo_model = YOLO("yolov8n.pt")
        except Exception:
            _yolo_model = False  # Disable and use mock
    return _yolo_model


def run_zone_detection(image_path: str | Path) -> List[ZoneDetection]:
    """
    Run object detection on image and map to zone types.
    Returns list of ZoneDetection with bbox (normalized 0-1), confidence, and optional area/length.
    """
    path = Path(image_path)
    if not path.exists():
        return []

    model = _load_yolo()
    if model is False:
        return _mock_detection(image_path)

    try:
        results = model(str(path), verbose=False)
        zones: List[ZoneDetection] = []
        # YOLOv8 COCO has classes like person, car; we map to our zones for demo.
        # In production: train custom model with labels wall, pathway, garden, tree, entrance.
        for r in results:
            if r.boxes is None:
                continue
            h, w = r.orig_shape[0], r.orig_shape[1]
            for box in r.boxes:
                xyxy = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                cls_id = int(box.cls[0])
                zone_type = ZONE_CLASSES[cls_id % len(ZONE_CLASSES)]
                x1, y1, x2, y2 = xyxy
                bbox_norm = [x1 / w, y1 / h, x2 / w, y2 / h]
                bbox_norm = [max(0, min(1, x)) for x in bbox_norm]
                area_m2 = ((x2 - x1) / w) * ((y2 - y1) / h) * 100
                length_m = ((x2 - x1) / w * 20) if zone_type in ("pathway", "wall") else None
                zones.append(
                    ZoneDetection(
                        zone_type=zone_type,
                        confidence=round(conf, 4),
                        bbox=bbox_norm,
                        area_m2=round(area_m2, 2),
                        length_m=round(length_m, 2) if length_m else None,
                    )
                )
        # Always suggest zones: if YOLO finds nothing (e.g. house at night), use mock
        if not zones:
            return _mock_detection(image_path)
        return zones[:20]
    except Exception:
        return _mock_detection(image_path)


def _mock_detection(image_path: str | Path) -> List[ZoneDetection]:
    """Fallback when YOLO is not available: return plausible mock zones.
    Confidence = bbox area as fraction of image (0-1), so the shown % is zone coverage, not detection score."""
    zones_with_bbox = [
        ("wall", [0.1, 0.2, 0.9, 0.5], 45.0, 12.0),
        ("pathway", [0.2, 0.6, 0.8, 0.85], 18.0, 6.0),
        ("garden", [0.15, 0.5, 0.5, 0.75], 25.0, None),
        ("tree", [0.55, 0.35, 0.75, 0.7], 8.0, None),
        ("entrance", [0.4, 0.45, 0.6, 0.65], 5.0, None),
    ]
    out = []
    for zone_type, bbox, area_m2, length_m in zones_with_bbox:
        x1, y1, x2, y2 = bbox
        area_frac = (x2 - x1) * (y2 - y1)  # fraction of image (0-1)
        confidence = round(area_frac, 4)
        out.append(
            ZoneDetection(
                zone_type=zone_type,
                confidence=confidence,
                bbox=bbox,
                area_m2=area_m2,
                length_m=length_m,
            )
        )
    return out
