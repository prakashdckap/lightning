"""Placement algorithm: pathway 1 per 2m, wall washer every 3m, tree 1 uplight per tree."""
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.scoring import score_products_for_zone
from app.models.database_models import Product
from app.models.schemas import ZoneDetection


def _positions_for_zone(zone: ZoneDetection, quantity: int) -> List[List[float]]:
    """
    Compute multiple (x, y) normalized positions so lights sit in the proper place.
    Wall: at foundation (bottom of bbox). Pathway: along path axis. Others: spread in zone.
    """
    x1, y1, x2, y2 = zone.bbox
    if quantity <= 0:
        quantity = 1
    positions: List[List[float]] = []
    z = zone.zone_type
    w_norm, h_norm = x2 - x1, y2 - y1

    if z == "wall":
        # Foundation level: bottom of wall bbox (y2) with tiny offset so lights sit at base
        wall_y = y2 - 0.06 * h_norm
        margin = 0.06 * w_norm
        for i in range(quantity):
            t = (i + 1) / (quantity + 1) if quantity > 1 else 0.5
            x = x1 + margin + (w_norm - 2 * margin) * t
            positions.append([x, wall_y])
    elif z == "pathway":
        # Spread along the path: use longer axis so lights follow path direction
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        if w_norm >= h_norm:
            for i in range(quantity):
                t = (i + 1) / (quantity + 1) if quantity > 1 else 0.5
                x = x1 + w_norm * t
                positions.append([x, cy])
        else:
            for i in range(quantity):
                t = (i + 1) / (quantity + 1) if quantity > 1 else 0.5
                y = y1 + h_norm * t
                positions.append([cx, y])
    elif z == "entrance":
        # Left and right of entrance
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        w = (x2 - x1) * 0.35
        for i in range(quantity):
            if quantity == 1:
                positions.append([cx, cy])
            else:
                t = i / max(1, quantity - 1)  # 0 to 1
                x = x1 + (x2 - x1) * (0.25 + 0.5 * t)
                positions.append([x, cy])
    elif z == "garden":
        # Slight spread within zone
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        w, h = (x2 - x1) * 0.4, (y2 - y1) * 0.4
        for i in range(quantity):
            if quantity == 1:
                positions.append([cx, cy])
            else:
                t = (i + 1) / (quantity + 1)
                offset_x = (t - 0.5) * w
                positions.append([cx + offset_x, cy])
    else:
        # tree or other: single or small spread around center
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        for i in range(quantity):
            if quantity == 1:
                positions.append([cx, cy])
            else:
                t = (i + 1) / (quantity + 1)
                positions.append([cx + (t - 0.5) * (x2 - x1) * 0.3, cy])
    return positions


# Rules: meters per fixture
PATHWAY_METERS_PER_LIGHT = 2.0
WALL_METERS_PER_LIGHT = 3.0
TREE_LIGHTS_PER_ITEM = 1
GARDEN_LIGHTS_PER_10M2 = 2
ENTRANCE_LIGHTS_DEFAULT = 2

# Default product suggestions when DB has no products (so preview always shows lights)
DEFAULT_PRODUCTS: dict[str, dict] = {
    "wall": {"id": 0, "name": "Wall Wash LED", "category": "wall", "lumens": 1200, "beam_angle": 90.0, "ip_rating": "IP65", "watt": 15.0, "price": 129.99, "image_url": None, "use_case": "Wall washing"},
    "pathway": {"id": 0, "name": "Pathway Bollard", "category": "pathway", "lumens": 800, "beam_angle": 60.0, "ip_rating": "IP65", "watt": 8.0, "price": 89.99, "image_url": None, "use_case": "Pathway"},
    "garden": {"id": 0, "name": "Garden Spotlight", "category": "garden", "lumens": 400, "beam_angle": 40.0, "ip_rating": "IP65", "watt": 5.0, "price": 59.99, "image_url": None, "use_case": "Garden"},
    "tree": {"id": 0, "name": "Tree Uplight", "category": "tree", "lumens": 700, "beam_angle": 25.0, "ip_rating": "IP65", "watt": 10.0, "price": 119.99, "image_url": None, "use_case": "Tree uplighting"},
    "entrance": {"id": 0, "name": "Entrance Sconce", "category": "entrance", "lumens": 600, "beam_angle": 120.0, "ip_rating": "IP44", "watt": 8.0, "price": 149.99, "image_url": None, "use_case": "Entrance"},
}


def _quantity_for_zone(zone: ZoneDetection) -> int:
    """Compute number of lights from zone size; cap by bbox so we don't overcrowd."""
    z = zone.zone_type
    x1, y1, x2, y2 = zone.bbox
    w_norm, h_norm = x2 - x1, y2 - y1
    area_frac = w_norm * h_norm

    if z == "pathway" and zone.length_m:
        n = max(1, int(zone.length_m / PATHWAY_METERS_PER_LIGHT))
        # Cap by path length in image: ~1 light per 20% of path axis
        axis = max(w_norm, h_norm)
        cap = max(1, int(axis / 0.18) + 1)
        return min(n, cap)
    if z == "wall" and zone.length_m:
        n = max(1, int(zone.length_m / WALL_METERS_PER_LIGHT))
        # Cap by wall width in image so placement looks proper (not clustered)
        cap = max(1, min(5, int(w_norm / 0.15) + 1))
        return min(n, cap)
    if z == "tree":
        return TREE_LIGHTS_PER_ITEM
    if z == "garden" and zone.area_m2:
        n = max(1, int(zone.area_m2 / 10 * GARDEN_LIGHTS_PER_10M2))
        cap = max(1, min(6, int(area_frac / 0.04) + 1))
        return min(n, cap)
    if z == "entrance":
        return min(ENTRANCE_LIGHTS_DEFAULT, max(1, int(area_frac / 0.03) + 1))
    return 1


def _center_bbox(bbox: List[float]) -> List[float]:
    """Return [cx, cy] normalized 0-1."""
    x1, y1, x2, y2 = bbox
    return [(x1 + x2) / 2, (y1 + y2) / 2]


async def compute_placements(
    session: AsyncSession,
    zones: List[ZoneDetection],
    image_width: int = 1920,
    image_height: int = 1080,
) -> List[dict]:
    """
    For each zone, score products, pick best, compute quantity and positions.
    Returns list of dicts suitable for JSON (Placement-like with product dict).
    """
    placements: List[dict] = []
    seen_zone_key: dict[str, int] = {}

    for zone in zones:
        products = await _get_products_by_category(session, zone.zone_type)
        if not products:
            # No products in DB for this zone (e.g. user removed them) — skip, don't suggest a default
            continue
        scored = score_products_for_zone(zone, products)
        if not scored:
            product_dict = _default_product(zone.zone_type)
            score = 0.8
            reasoning = "Default suggestion"
        else:
            best = scored[0]
            product_dict = _product_to_dict(best["product"])
            score = round(best["score"], 4)
            reasoning = best.get("reasoning")

        quantity = _quantity_for_zone(zone)
        positions_norm = _positions_for_zone(zone, quantity)
        position_norm = positions_norm[0] if positions_norm else _center_bbox(zone.bbox)
        position_px = [
            int(position_norm[0] * image_width),
            int(position_norm[1] * image_height),
        ]
        positions_px = [
            [int(p[0] * image_width), int(p[1] * image_height)]
            for p in positions_norm
        ]
        key = zone.zone_type
        seen_zone_key[key] = seen_zone_key.get(key, 0) + 1
        placements.append({
            "zone_type": zone.zone_type,
            "product": product_dict,
            "quantity": quantity,
            "position_px": position_px,
            "position_normalized": position_norm,
            "positions_normalized": positions_norm,
            "positions_px": positions_px,
            "zone_bbox": zone.bbox,
            "score": score,
            "reasoning": reasoning,
        })
    return placements


def _default_product(category: str) -> dict:
    """Return a default product dict when DB has no products for this category."""
    return DEFAULT_PRODUCTS.get(category, DEFAULT_PRODUCTS["pathway"]).copy()


def _product_to_dict(p: Product) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "category": p.category,
        "lumens": p.lumens,
        "beam_angle": p.beam_angle,
        "ip_rating": p.ip_rating,
        "watt": p.watt,
        "price": float(p.price),
        "image_url": p.image_url,
        "use_case": p.use_case,
    }


async def _get_products_by_category(session: AsyncSession, category: str) -> List[Product]:
    from sqlalchemy import select
    result = await session.execute(select(Product).where(Product.category == category).limit(20))
    return list(result.scalars().all())
