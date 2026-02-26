"""
IC (Inpainting + Composition): Stable Diffusion Inpainting for realistic light insertion,
then composition with glow overlay. Optional; requires diffusers + torch.
"""
import logging
from pathlib import Path
from typing import List

import numpy as np

logger = logging.getLogger(__name__)
_pipeline = None


def _load_inpaint_pipeline():
    """Lazy-load SD Inpainting pipeline."""
    global _pipeline
    if _pipeline is not None:
        return _pipeline
    try:
        from diffusers import StableDiffusionInpaintPipeline
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _pipeline = StableDiffusionInpaintPipeline.from_pretrained(
            "runwayml/stable-diffusion-inpainting",
            torch_dtype=torch.float16 if device == "cuda" else torch.float32,
            safety_checker=None,
        )
        _pipeline = _pipeline.to(device)
        return _pipeline
    except Exception as e:
        logger.warning("IC: failed to load inpainting pipeline: %s", e)
        _pipeline = False
        return False


def _placement_mask_pil(w: int, h: int, placements: List[dict], dilation: int = 40) -> "Image.Image":
    """Build a binary mask (PIL L mode) where lights are placed; dilate so inpainting has area to fill."""
    from PIL import Image, ImageDraw, ImageFilter
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    for p in placements:
        pos_norm = p.get("position_normalized") or (0.5, 0.5)
        if p.get("position_px"):
            x = int(p["position_px"][0] * w / 1920)
            y = int(p["position_px"][1] * h / 1080)
        else:
            x = int(pos_norm[0] * w)
            y = int(pos_norm[1] * h)
        r = dilation
        draw.ellipse((x - r, y - r, x + r, y + r), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=dilation // 2))
    return mask


def inpaint_then_compose(
    image_path: str | Path,
    placements: List[dict],
    output_path: str | Path,
    max_size: int = 1024,
    prompt: str = "neutral white outdoor landscape lighting, soft glow, natural",
    num_inference_steps: int = 25,
) -> bool:
    """
    IC: Inpaint light regions with SD, then return the inpainted image (caller can composite glows on top).
    Returns True if inpainting ran; False to fall back to composition-only.
    """
    from PIL import Image
    path_src = Path(image_path)
    path_dst = Path(output_path)
    if not path_src.exists() or not placements:
        return False
    pipe = _load_inpaint_pipeline()
    if pipe is False:
        return False
    try:
        img = Image.open(path_src).convert("RGB")
    except Exception:
        return False
    w, h = img.size
    if max(w, h) > max_size:
        ratio = max_size / max(w, h)
        w, h = int(w * ratio), int(h * ratio)
        img = img.resize((w, h), Image.Resampling.LANCZOS)
    mask_pil = _placement_mask_pil(w, h, placements)
    # Inpaint: image and mask must be same size; pipeline expects 512x512 often
    target_size = 512
    img_s = img.resize((target_size, target_size), Image.Resampling.LANCZOS)
    mask_s = mask_pil.resize((target_size, target_size), Image.Resampling.LANCZOS)
    try:
        out = pipe(
            prompt=prompt,
            image=img_s,
            mask_image=mask_s,
            num_inference_steps=num_inference_steps,
        ).images[0]
    except Exception as e:
        logger.warning("IC: inpainting inference failed: %s", e)
        return False
    out = out.resize((w, h), Image.Resampling.LANCZOS)
    path_dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(path_dst, "JPEG", quality=88, optimize=True)
    return True
