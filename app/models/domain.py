import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class BaleStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    MATCHED = "MATCHED"
    IN_TRANSIT = "IN_TRANSIT"


class RecipeStatus(str, Enum):
    ACTIVE = "ACTIVE"
    FULFILLED = "FULFILLED"
    SUSPENDED = "SUSPENDED"


class SortingFacility(Base):
    __tablename__ = "sorting_facilities"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    bales: Mapped[list["TextileBale"]] = relationship(back_populates="facility")


class RecyclingFactory(Base):
    __tablename__ = "recycling_factories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    erp_provider: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g., SAP, Oracle

    recipes: Mapped[list["ChemicalRecipe"]] = relationship(back_populates="factory")


class TextileBale(Base):
    __tablename__ = "textile_bales"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    facility_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sorting_facilities.id"), nullable=False)
    weight_kg: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    material: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    color: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    purity_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    spandex_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[BaleStatus] = mapped_column(String(50), default=BaleStatus.AVAILABLE, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    facility: Mapped["SortingFacility"] = relationship(back_populates="bales")

    __table_args__ = (
        CheckConstraint("purity_pct >= 0 AND purity_pct <= 100", name="check_bale_purity"),
        CheckConstraint("spandex_pct >= 0 AND spandex_pct <= 100", name="check_bale_spandex"),
        Index("idx_bale_matching_lookup", "material", "color", "status"),
    )


class ChemicalRecipe(Base):
    __tablename__ = "chemical_recipes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    factory_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recycling_factories.id"), nullable=False)
    required_material: Mapped[str] = mapped_column(String(100), nullable=False)
    required_color: Mapped[str] = mapped_column(String(50), nullable=False)
    min_purity_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    max_spandex_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    target_volume_kg: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    fulfilled_volume_kg: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0)
    status: Mapped[RecipeStatus] = mapped_column(String(50), default=RecipeStatus.ACTIVE, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    factory: Mapped["RecyclingFactory"] = relationship(back_populates="recipes")

    __table_args__ = (
        CheckConstraint("min_purity_pct >= 0 AND min_purity_pct <= 100", name="check_recipe_purity"),
        CheckConstraint("max_spandex_pct >= 0 AND max_spandex_pct <= 100", name="check_recipe_spandex"),
        Index("idx_recipe_matching_lookup", "required_material", "required_color", "status"),
    )


class MatchLog(Base):
    __tablename__ = "match_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bale_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("textile_bales.id"), unique=True, nullable=False)
    recipe_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chemical_recipes.id"), nullable=False)
    allocated_weight_kg: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    erp_sync_status: Mapped[str] = mapped_column(String(50), default="PENDING")
    matched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
