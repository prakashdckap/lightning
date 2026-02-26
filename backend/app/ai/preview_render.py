"""
Realistic lighting preview: glow simulation, product images at placements,
gamma correction, night-mode, shadow blending. Optimized for web (resized output).
"""
from pathlib import Path
from typing import List, Optional

# Web-optimized max dimension; keeps aspect ratio
MAX_WEB_SIZE = 1280
# Default gamma for display (sRGB-like)
GAMMA = 2.2
# Night mode: darken factor (0–1), blue shift strength
NIGHT_DARKEN = 0.35
NIGHT_BLUE_SHIFT = 0.12
# Glow: subtler radius for a more natural look (not a hazy wash)
GLOW_RADIUS_SCALE = 0.10
GLOW_RADIUS_MIN = 45
GLOW_RADIUS_MAX = 160
# Neutral white so lights brighten without adding warm tint; original image colors stay true
GLOW_COLOR = (255, 255, 255)
# Light source: bright disc at each placement so the fixture is visible (not just glow)
LIGHT_SOURCE_RADIUS_MIN = 8
LIGHT_SOURCE_RADIUS_MAX = 22
LIGHT_SOURCE_COLOR = (255, 255, 255)  # neutral white, no warm cast on original
# Vignette strength (0 = none, 1 = strong)
VIGNETTE_STRENGTH = 0.25
# Glow blend strength (0–1); lower = more natural, less hazy
GLOW_BLEND_STRENGTH = 0.65
# Reduce warmth so preview matches original color balance (R/G scale down, B up)
WARMTH_REDUCTION_R = 0.94
WARMTH_REDUCTION_G = 0.97
WARMTH_REDUCTION_B = 1.06


def _resize_for_web(img, max_size: int = MAX_WEB_SIZE) -> "Image.Image":
    from PIL import Image
    w, h = img.size
    if max(w, h) <= max_size:
        return img
    if w >= h:
        new_w = max_size
        new_h = int(round(h * max_size / w))
    else:
        new_h = max_size
        new_w = int(round(w * max_size / h))
    return img.resize((new_w, new_h), Image.Resampling.LANCZOS)


def _reduce_warmth(img: "Image.Image") -> "Image.Image":
    """Apply a subtle cool shift so output does not look warm; keeps original feel."""
    from PIL import Image
    img = img.convert("RGB")
    r, g, b = img.split()
    r = r.point(lambda v: min(255, int(v * WARMTH_REDUCTION_R)))
    g = g.point(lambda v: min(255, int(v * WARMTH_REDUCTION_G)))
    b = b.point(lambda v: min(255, int(v * WARMTH_REDUCTION_B)))
    return Image.merge("RGB", (r, g, b))


def _gamma_correct(img, gamma: float = GAMMA) -> "Image.Image":
    from PIL import Image
    from math import pow
    img = img.convert("RGB")
    inv_gamma = 1.0 / gamma
    table = [min(255, int(round(pow(i / 255.0, inv_gamma) * 255))) for i in range(256)]
    # Apply LUT per channel (PIL point() with one LUT can fail on RGB in some versions)
    r, g, b = img.split()
    r = r.point(table)
    g = g.point(table)
    b = b.point(table)
    return Image.merge("RGB", (r, g, b))


def _night_mode(img) -> "Image.Image":
    """Darken and apply blue shift for night atmosphere."""
    from PIL import Image
    img = img.convert("RGB")
    w, h = img.size
    pixels = img.load()
    out = Image.new("RGB", (w, h))
    out_pix = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            # Darken
            r = int(r * NIGHT_DARKEN)
            g = int(g * NIGHT_DARKEN)
            b = int(b * NIGHT_DARKEN)
            # Blue shift: add a bit of blue, reduce red
            b = min(255, int(b + 255 * NIGHT_BLUE_SHIFT))
            r = max(0, int(r - 255 * NIGHT_BLUE_SHIFT * 0.5))
            out_pix[x, y] = (r, g, b)
    return out


def _night_mode_fast(img) -> "Image.Image":
    """Faster night mode using point operations and blend."""
    from PIL import Image
    img = img.convert("RGB")
    # Darken: multiply by factor
    darkened = img.point(lambda v: int(v * NIGHT_DARKEN))
    # Simple blue tint: increase blue channel
    r, g, b = darkened.split()
    b = b.point(lambda v: min(255, int(v + 255 * NIGHT_BLUE_SHIFT)))
    r = r.point(lambda v: max(0, int(v - 255 * NIGHT_BLUE_SHIFT * 0.5)))
    return Image.merge("RGB", (r, g, b))


def _vignette(img, strength: float = VIGNETTE_STRENGTH) -> "Image.Image":
    """Darken edges (shadow blending): center bright, edges darker. Fast path with numpy."""
    from PIL import Image
    w, h = img.size
    dark = img.point(lambda v: int(v * (1.0 - strength)))
    try:
        import numpy as np
        cy, cx = h / 2.0, w / 2.0
        yg, xg = np.ogrid[:h, :w]
        d = np.sqrt((xg - cx) ** 2 + (yg - cy) ** 2)
        max_d = np.sqrt(cx * cx + cy * cy)
        t = np.clip(d / max_d, 0, 1)
        factor = 1.0 - (1.0 - (1.0 - t) ** 1.5) * strength
        mask_arr = np.clip(factor * 255, 0, 255).astype(np.uint8)
        mask = Image.fromarray(mask_arr, "L")
    except ImportError:
        import math
        cx, cy = w / 2.0, h / 2.0
        max_d = math.sqrt(cx * cx + cy * cy)
        mask = Image.new("L", (w, h))
        mask_pix = mask.load()
        for y in range(h):
            for x in range(w):
                t = min(1.0, math.sqrt((x - cx) ** 2 + (y - cy) ** 2) / max_d)
                factor = 1.0 - (1.0 - (1.0 - t) ** 1.5) * strength
                mask_pix[x, y] = int(255 * max(0, min(1, factor)))
    return Image.composite(img, dark, mask)


def _glow_radius_for_placement(placement: dict, diag: float) -> int:
    """Radius in pixels from lumens and zone."""
    lumens = 500
    if isinstance(placement.get("product"), dict):
        lumens = placement["product"].get("lumens") or 500
    q = placement.get("quantity", 1)
    raw = int(diag * GLOW_RADIUS_SCALE * (lumens / 500.0) * (0.7 + 0.3 * min(q, 3)))
    return max(GLOW_RADIUS_MIN, min(GLOW_RADIUS_MAX, raw))


def _make_single_glow(radius: int, color: tuple = GLOW_COLOR) -> "Image.Image":
    """Single radial glow patch (RGBA) — subtle, natural-looking pool of light."""
    from PIL import Image, ImageDraw, ImageFilter
    size = radius * 4
    center = size // 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Smaller, softer core so it doesn't look like a bright wash
    core_r = max(3, int(radius * 0.4))
    draw.ellipse((center - core_r, center - core_r, center + core_r, center + core_r),
                 fill=(*color, 160))
    # Softer halo so glow is localized and natural
    img = img.filter(ImageFilter.GaussianBlur(radius=max(2, int(radius * 0.6))))
    return img


def _placement_xy(p: dict, w: int, h: int) -> tuple[int, int]:
    """Get (x, y) pixel position for a placement; fallback to image center."""
    pos_norm = p.get("position_normalized")
    if pos_norm and len(pos_norm) >= 2:
        return int(pos_norm[0] * w), int(pos_norm[1] * h)
    if p.get("position_px") and len(p["position_px"]) >= 2:
        return (
            int(p["position_px"][0] * w / 1920),
            int(p["position_px"][1] * h / 1080),
        )
    return w // 2, h // 2


def _placement_positions(p: dict, w: int, h: int) -> List[tuple[int, int]]:
    """All (x, y) pixel positions for this placement (one per fixture when quantity > 1)."""
    positions_norm = p.get("positions_normalized")
    if positions_norm and len(positions_norm) > 0:
        return [
            (int(nx * w), int(ny * h))
            for nx, ny in positions_norm
        ]
    positions_px = p.get("positions_px")
    if positions_px and len(positions_px) > 0:
        # Scale from reference 1920x1080 to current w,h
        return [
            (int(px[0] * w / 1920), int(px[1] * h / 1080))
            for px in positions_px
        ]
    return [_placement_xy(p, w, h)]


def _zone_scale_max_dim(placement: dict, w: int, h: int) -> int:
    """
    Max dimension (pixels) for product/glow at this placement, based on zone size.
    Larger zones (e.g. wall) get proportionally larger lights; smaller zones (path) stay smaller.
    """
    bbox = placement.get("zone_bbox")
    min_side = min(w, h)
    base_dim = max(28, int(min_side * 0.035))
    if not bbox or len(bbox) < 4:
        return max(base_dim, int(min_side * PRODUCT_IMAGE_MAX_DIM))
    x1, y1, x2, y2 = bbox
    area_norm = (x2 - x1) * (y2 - y1)
    zone_type = placement.get("zone_type", "")
    # Scale by zone type: wall gets larger representation, pathway smaller
    type_scale = {"wall": 1.35, "pathway": 0.85, "garden": 1.0, "entrance": 0.9, "tree": 1.0}.get(zone_type, 1.0)
    area_factor = min(1.2, area_norm * 2.5) * type_scale
    dim = int(min_side * (0.025 + 0.06 * area_factor))
    return max(base_dim, min(dim, int(min_side * 0.12)))


def _glow_layer(size: tuple, placements: List[dict], base_diag: float) -> "Image.Image":
    """Alpha layer of all glows at each fixture position (multiple per placement when quantity > 1)."""
    from PIL import Image
    w, h = size
    diag = (w * w + h * h) ** 0.5
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    for p in placements:
        radius = _glow_radius_for_placement(p, diag)
        # Slightly smaller glow per light when many in one zone so it doesn't blob
        n_pos = len(_placement_positions(p, w, h))
        r = max(GLOW_RADIUS_MIN, int(radius * (0.85 if n_pos > 2 else 1.0)))
        patch = _make_single_glow(r)
        for x, y in _placement_positions(p, w, h):
            px, py = x - patch.size[0] // 2, y - patch.size[1] // 2
            layer.paste(patch, (px, py), patch)
    return layer


def _product_image_path(image_url: Optional[str]) -> Optional[Path]:
    """Resolve product image_url (e.g. /files/product_images/PTH-200-WW.png) to local filesystem path."""
    if not image_url or not image_url.strip().startswith("/files/"):
        return None
    key = image_url.strip().removeprefix("/files/").lstrip("/")
    if not key:
        return None
    try:
        from app.utils.storage import get_local_path
        path = get_local_path(key)
        return path if path.exists() else None
    except Exception:
        return None


def _load_product_image(image_url: Optional[str], max_size: int) -> Optional["Image.Image"]:
    """Load product image as RGBA, resized so longest side is max_size. Returns None if not available."""
    path = _product_image_path(image_url)
    if not path:
        return None
    try:
        from PIL import Image
        img = Image.open(path).convert("RGBA")
        w, h = img.size
        if max(w, h) <= max_size:
            pass
        else:
            if w >= h:
                new_w, new_h = max_size, int(round(h * max_size / w))
            else:
                new_h, new_w = max_size, int(round(w * max_size / h))
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        return _neutralize_rgba(img)
    except Exception:
        return None


def _neutralize_rgba(img: "Image.Image") -> "Image.Image":
    """Convert RGBA image to neutral (grayscale) so pasted product icons don't add warm cast to preview."""
    from PIL import Image, ImageChops
    r, g, b, a = img.split()
    # Luminance-based neutral: R=G=B = luminance, keep alpha
    lum = Image.eval(r, lambda v: int(v * 0.299))
    lum = ImageChops.add(lum, Image.eval(g, lambda v: int(v * 0.587)))
    lum = ImageChops.add(lum, Image.eval(b, lambda v: int(v * 0.114)))
    return Image.merge("RGBA", (lum, lum, lum, a))


def _light_sources_layer(size: tuple, placements: List[dict]) -> "Image.Image":
    """Fallback: bright disc at each placement when product image is not available."""
    from PIL import Image, ImageDraw
    w, h = size
    diag = (w * w + h * h) ** 0.5
    r = max(LIGHT_SOURCE_RADIUS_MIN, min(LIGHT_SOURCE_RADIUS_MAX, int(diag * 0.018)))
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for p in placements:
        x, y = _placement_xy(p, w, h)
        draw.ellipse(
            (x - r, y - r, x + r, y + r),
            fill=(*LIGHT_SOURCE_COLOR, 255),
            outline=(255, 255, 255, 180),
        )
    return layer


# Max height (pixels) for a product image on the preview; scale with image size
PRODUCT_IMAGE_MAX_DIM = 0.07  # fraction of min(w,h)


def _product_images_layer(size: tuple, placements: List[dict]) -> "Image.Image":
    """
    RGBA layer with product images at each fixture position. Size scales by zone (building/area).
    Wall lights: larger and lower in bbox; path lights: smaller. Bottom-center anchor per light.
    """
    from PIL import Image, ImageDraw
    w, h = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    for p in placements:
        max_dim = _zone_scale_max_dim(p, w, h)
        product = p.get("product") if isinstance(p.get("product"), dict) else {}
        image_url = product.get("image_url") if product else None
        sprite = _load_product_image(image_url, max_dim)
        zone_type = p.get("zone_type", "")
        # Anchor: bottom of sprite at (x,y) so fixture sits at placement (foundation for wall, ground for path)
        for x, y in _placement_positions(p, w, h):
            if sprite is not None and sprite.size[0] > 0 and sprite.size[1] > 0:
                sw, sh = sprite.size
                left = x - sw // 2
                top = y - sh  # base of fixture at placement point (proper place)
                if left < 0:
                    left = 0
                if left + sw > w:
                    left = w - sw
                if top < 0:
                    top = 0
                if top + sh > h:
                    top = h - sh
                layer.paste(sprite, (left, top), sprite)
            else:
                diag = (w * w + h * h) ** 0.5
                r = max(LIGHT_SOURCE_RADIUS_MIN, min(LIGHT_SOURCE_RADIUS_MAX, max_dim // 3))
                draw = ImageDraw.Draw(layer)
                draw.ellipse(
                    (x - r, y - r, x + r, y + r),
                    fill=(*LIGHT_SOURCE_COLOR, 255),
                    outline=(255, 255, 255, 180),
                )
    return layer


def render_preview(
    original_path: str | Path,
    placements: List[dict],
    output_path: str | Path,
    max_size: int = MAX_WEB_SIZE,
    gamma: float = GAMMA,
    night_darken: float = NIGHT_DARKEN,
    vignette_strength: float = VIGNETTE_STRENGTH,
    use_original_base: bool = True,
) -> bool:
    """
    Generate preview: original image (or optional night mode) as base, then glow + product images on top.
    When use_original_base=True, the base is the unaltered original so it looks like "original + lights".
    """
    from PIL import Image
    path_src = Path(original_path)
    path_dst = Path(output_path)
    if not path_src.exists():
        return False
    try:
        img = Image.open(path_src).convert("RGB")
    except Exception:
        return False
    w, h = img.size
    img = _resize_for_web(img, max_size)
    w, h = img.size
    # Base: keep original image look (no contrast/color change), or apply optional night/vignette
    if use_original_base:
        base = img.copy()
    else:
        base = _night_mode_fast(img)
        base = _vignette(base, vignette_strength)
    # Glow layer: soft illumination at each placement (reduced strength for natural look)
    glow = _glow_layer((w, h), placements, (w * w + h * h) ** 0.5)
    if GLOW_BLEND_STRENGTH < 1.0:
        r, g, b, a = glow.split()
        a = a.point(lambda v: int(v * GLOW_BLEND_STRENGTH))
        glow = Image.merge("RGBA", (r, g, b, a))
    # Product images (or fallback discs) at each placement so the actual fixtures are visible
    lights = _product_images_layer((w, h), placements)
    base_rgba = base.convert("RGBA")
    composed = Image.alpha_composite(base_rgba, glow)
    composed = Image.alpha_composite(composed, lights)
    composed = composed.convert("RGB")
    # When preserving original look: only alpha_composite above (no lighter/reduce_warmth/gamma)
    # so we don't blow out to white or alter the rest of the image.
    if not use_original_base:
        from PIL import ImageChops
        glow_rgb = glow.convert("RGB")
        composed = ImageChops.lighter(composed, glow_rgb)
        lights_rgb = lights.convert("RGB")
        composed = ImageChops.lighter(composed, lights_rgb)
        composed = _reduce_warmth(composed)
        composed = _gamma_correct(composed, gamma)
    path_dst.parent.mkdir(parents=True, exist_ok=True)
    # Save as JPEG for smaller size on web
    composed.save(path_dst, "JPEG", quality=88, optimize=True)
    return True
