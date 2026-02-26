"""Preview generation: IC (Inpainting + Composition) when enabled, else original + glow + lights."""
import logging
from pathlib import Path
from typing import List, Optional

from app.ai.preview_render import render_preview
from app.config import get_settings

logger = logging.getLogger(__name__)


def generate_preview(
    original_path: str | Path,
    placements: List[dict],
    output_path: str | Path,
    width: int = 1024,
    height: int = 768,
    prompt: Optional[str] = None,
) -> tuple[bool, bool]:
    """
    Generate preview with recreation (glow + lights on original).
    When USE_INPAINTING=True, tries IC then uses original as base + glow + lights.
    Otherwise uses render_preview (original + glow + lights). Returns (success, ic_used).
    """
    path_src = Path(original_path)
    path_dst = Path(output_path)
    if not path_src.exists():
        return False, False
    settings = get_settings()

    if settings.use_inpainting and placements:
        logger.info("Attempting IC (inpainting + composition) for preview.")
        try:
            from app.ai.inpaint_ic import inpaint_then_compose
            from app.ai.preview_render import _glow_layer, _product_images_layer, _resize_for_web
            from PIL import Image
            # User prompt guides inpainting style; default keeps neutral outdoor lighting
            ic_prompt = (prompt or "").strip() or "neutral white outdoor landscape lighting, soft glow, natural"
            # Run inpainting (writes to path_dst); we then overwrite with original + glow + lights
            if inpaint_then_compose(path_src, placements, path_dst, max_size=1024, prompt=ic_prompt):
                # Use original as base + glow + lights so preview shows recreation with natural look
                img = Image.open(path_src).convert("RGB")
                img = _resize_for_web(img, 1024)
                w, h = img.size
                glow = _glow_layer((w, h), placements, (w * w + h * h) ** 0.5)
                lights = _product_images_layer((w, h), placements)
                base_rgba = img.convert("RGBA")
                composed = Image.alpha_composite(base_rgba, glow)
                composed = Image.alpha_composite(composed, lights)
                composed = composed.convert("RGB")
                path_dst.parent.mkdir(parents=True, exist_ok=True)
                composed.save(path_dst, "JPEG", quality=88, optimize=True)
                return True, True
            logger.warning("IC skipped: inpaint_then_compose returned False")
        except Exception as e:
            logger.warning("IC failed, using composition-only: %s", e)
    try:
        if placements and render_preview(path_src, placements, path_dst, max_size=1280):
            return True, False
    except Exception:
        pass
    try:
        import shutil
        shutil.copy2(path_src, path_dst)
        return True, False
    except Exception:
        return False, False
