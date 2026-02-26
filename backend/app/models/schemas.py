"""Pydantic request/response schemas."""
from typing import Any, Optional

from pydantic import BaseModel, Field


class ZoneDetection(BaseModel):
    """Detected zone from image (wall, pathway, garden, tree, entrance)."""

    zone_type: str = Field(..., description="wall | pathway | garden | tree | entrance")
    confidence: float = Field(..., ge=0, le=1)
    bbox: list[float] = Field(..., description="[x1, y1, x2, y2] normalized 0-1")
    area_m2: Optional[float] = Field(None, description="Estimated area in square meters")
    length_m: Optional[float] = Field(None, description="Length in meters (pathway/wall)")


class ProductOut(BaseModel):
    """Product in API responses."""

    id: int
    name: str
    category: str
    lumens: Optional[int] = None
    beam_angle: Optional[float] = None
    ip_rating: Optional[str] = None
    watt: Optional[float] = None
    price: float
    image_url: Optional[str] = None
    use_case: Optional[str] = None

    class Config:
        from_attributes = True


class Placement(BaseModel):
    """A single light placement with product recommendation."""

    zone_type: str
    product: ProductOut
    quantity: int
    position_px: Optional[list[float]] = None  # [x, y] in image pixels
    position_normalized: Optional[list[float]] = None  # [x, y] 0-1
    score: float = Field(..., description="Placement match score 0-1")
    reasoning: Optional[str] = None


class CostBreakdown(BaseModel):
    """Cost estimation breakdown."""

    products_total: float = Field(..., description="Sum of (price * quantity) per product")
    installation_total: float = Field(..., description="Installation cost")
    wiring_total: float = Field(..., description="Wiring cost (per meter)")
    total: float = Field(..., description="Grand total")
    line_items: list[dict[str, Any]] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    """Response for GET /analysis/{id}."""

    id: str
    status: str
    original_image_url: str
    preview_image_url: Optional[str] = None
    prompt: Optional[str] = Field(None, description="User prompt used to guide preview style (e.g. inpainting)")
    zones: list[ZoneDetection] = Field(default_factory=list)
    placements: list[Placement] = Field(default_factory=list)
    sam2_used: bool = Field(False, description="Whether SAM 2 was used for zone refinement")
    ic_used: bool = Field(False, description="Whether IC (Inpainting + Composition) was used for preview")
    explanation: Optional[str] = None
    error_message: Optional[str] = None


class EstimateResponse(BaseModel):
    """Response for GET /estimate/{id}."""

    id: str
    cost_breakdown: CostBreakdown
    explanation: Optional[str] = None
    placements_summary: list[dict[str, Any]] = Field(default_factory=list)
