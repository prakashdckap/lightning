"""Placement scoring: rule-based filtering + weighted scoring for product–zone match."""
from typing import List

from app.models.database_models import Product
from app.models.schemas import ZoneDetection


# Weights for weighted score (sum to 1.0)
W_LUMENS = 0.22
W_BEAM = 0.20
W_IP = 0.18
W_USE_CASE = 0.20
W_PRICE = 0.12
W_ZONE_SCALE = 0.08  # Suitability to zone size (proper light for area)


def score_products_for_zone(zone: ZoneDetection, products: List[Product]) -> List[dict]:
    """
    Filter products by category and optional rules, then score each.
    Returns list of { "product", "score", "reasoning" } sorted by score descending.
    """
    filtered = [p for p in products if p.category.lower() == zone.zone_type.lower()]
    if not filtered:
        filtered = list(products)

    scored = []
    for p in filtered:
        s, reason = _score_one(zone, p)
        scored.append({"product": p, "score": s, "reasoning": reason})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored


def _zone_area_frac(zone: ZoneDetection) -> float:
    """Normalized zone area (0-1) from bbox for scale-aware scoring."""
    bbox = zone.bbox
    if not bbox or len(bbox) < 4:
        return 0.1
    x1, y1, x2, y2 = bbox
    return (x2 - x1) * (y2 - y1)


def _score_one(zone: ZoneDetection, p: Product) -> tuple[float, str]:
    """Single product score in [0, 1] and short reasoning. Favors lights suitable for zone size."""
    parts = []
    area_frac = _zone_area_frac(zone)

    # Lumens: pathway/entrance need more; garden/tree moderate; wall washers moderate-high
    lumens_score = 0.5
    if p.lumens is not None:
        if zone.zone_type in ("pathway", "entrance") and p.lumens >= 500:
            lumens_score = 0.7 + min(0.3, (p.lumens - 500) / 2000)
        elif zone.zone_type in ("wall", "tree") and 200 <= p.lumens <= 1500:
            lumens_score = 0.8
        elif zone.zone_type == "garden" and 100 <= p.lumens <= 800:
            lumens_score = 0.8
        else:
            lumens_score = 0.5 + min(0.3, p.lumens / 2000)
        lumens_score = min(1.0, lumens_score)
    parts.append(f"lumens={p.lumens}")

    # Beam angle: pathway linear spread; wall wash wide; tree uplight narrow/medium
    beam_score = 0.6
    if p.beam_angle is not None:
        if zone.zone_type == "pathway" and 30 <= p.beam_angle <= 90:
            beam_score = 0.9
        elif zone.zone_type == "wall" and p.beam_angle >= 45:
            beam_score = 0.85
        elif zone.zone_type == "tree" and 15 <= p.beam_angle <= 60:
            beam_score = 0.85
        else:
            beam_score = 0.6
        parts.append(f"beam={p.beam_angle}°")

    # IP rating: outdoor zones need IP44+; pathway/garden IP65 preferred
    ip_score = 0.5
    if p.ip_rating:
        ip_val = _ip_numeric(p.ip_rating)
        if zone.zone_type in ("pathway", "garden", "tree", "entrance") and ip_val >= 65:
            ip_score = 1.0
        elif ip_val >= 44:
            ip_score = 0.8
        parts.append(f"IP{p.ip_rating}")
    else:
        parts.append("IP?")

    # Use case text match (bonus)
    use_case_score = 0.5
    if p.use_case and zone.zone_type.lower() in p.use_case.lower():
        use_case_score = 0.9
    parts.append("use_case_ok" if use_case_score > 0.5 else "use_case_na")

    # Price: prefer mid-range (normalize to 0–1; sweet spot ~$80–$200)
    price_score = 0.6
    if p.price:
        if 50 <= p.price <= 250:
            price_score = 0.8 + 0.2 * (1 - abs(p.price - 150) / 150)
        elif p.price < 200:
            price_score = 0.7
        price_score = min(1.0, price_score)
    parts.append(f"${p.price}")

    # Zone scale: small zone → prefer moderate lumens; large zone → allow higher output (suitable fit)
    zone_scale_score = 0.6
    if p.lumens is not None:
        if area_frac < 0.05 and p.lumens <= 600:
            zone_scale_score = 0.95  # Small zone, compact light
        elif 0.05 <= area_frac < 0.15 and 400 <= p.lumens <= 1200:
            zone_scale_score = 0.9
        elif area_frac >= 0.15 and p.lumens >= 500:
            zone_scale_score = 0.85  # Large zone, enough output
        elif area_frac >= 0.08:
            zone_scale_score = 0.75
    parts.append("scale_ok")

    total = (
        W_LUMENS * lumens_score
        + W_BEAM * beam_score
        + W_IP * ip_score
        + W_USE_CASE * use_case_score
        + W_PRICE * price_score
        + W_ZONE_SCALE * zone_scale_score
    )
    total = min(1.0, total)
    reason = "; ".join(parts)
    return round(total, 4), reason


def _ip_numeric(rating: str) -> int:
    """Extract numeric part of IP rating (e.g. IP65 -> 65)."""
    s = rating.strip().upper().replace("IP", "")
    try:
        return int("".join(c for c in s if c.isdigit())[:2])
    except (ValueError, IndexError):
        return 0
