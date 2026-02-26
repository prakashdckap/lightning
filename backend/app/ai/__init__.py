"""AI modules: detection, segmentation, depth, placement, inpainting, explanation."""
from app.ai.detector import run_zone_detection
from app.ai.placement import compute_placements
from app.ai.scoring import score_products_for_zone

__all__ = ["run_zone_detection", "compute_placements", "score_products_for_zone"]
