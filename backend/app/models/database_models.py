"""SQLAlchemy database models."""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, Float, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class Product(Base):
    """Lighting product catalog."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)  # pathway, wall, garden, tree, entrance
    lumens: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    beam_angle: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ip_rating: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)  # IP44, IP65, etc.
    watt: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    use_case: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name={self.name}, category={self.category})>"


class AnalysisJob(Base):
    """Tracks an analysis job (upload -> zones -> placements -> estimate)."""

    __tablename__ = "analysis_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    original_image_url: Mapped[str] = mapped_column(String(512), nullable=False)
    preview_image_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending, processing, completed, failed
    zones: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # List of ZoneDetection
    placements: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # List of placements with product refs
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cost_breakdown: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    total_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sam2_used: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=False)
    ic_used: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=False)
    prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
