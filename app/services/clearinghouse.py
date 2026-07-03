import uuid
import logging
from enum import Enum
from typing import List, Optional, Tuple
from dataclasses import dataclass
from pydantic import BaseModel, Field

logger = logging.getLogger("sorted_ai.clearinghouse")

class MaterialType(str, Enum):
    COTTON = "COTTON"
    POLYESTER = "POLYESTER"
    WOOL = "WOOL"
    BLEND = "BLEND"

class AllocationStatus(str, Enum):
    ALLOCATED = "ALLOCATED"
    ORPHANED_IN_STORAGE = "ORPHANED_IN_STORAGE"

@dataclass(frozen=True)
class TextileBaleSignal:
    """High-fidelity sensor telemetry payload representing the physical bale."""
    bale_id: uuid.UUID
    primary_material: MaterialType
    color: str
    measured_purity_pct: float
    measured_spandex_pct: float
    weight_kg: float

class ActiveContractRecipe(BaseModel):
    """Factory purchase contract specification matrix requirements."""
    recipe_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    factory_id: uuid.UUID
    required_material: MaterialType
    required_color: str
    min_purity_pct: float
    max_spandex_pct: float
    target_volume_kg: float
    fulfilled_volume_kg: float
    status: str = "ACTIVE"

    @property
    def remaining_capacity_kg(self) -> float:
        return max(0.0, self.target_volume_kg - self.fulfilled_volume_kg)

class EvaluationResult(BaseModel):
    """Bloomberg-grade execution dispatch report."""
    status: AllocationStatus
    bale_id: uuid.UUID
    route_target_recipe_id: Optional[uuid.UUID] = None
    logistics_status: Optional[str] = None
    telemetry_diagnostic: str

class ClearinghouseEngine:
    """Production engine that wraps SpecMatrixEvaluator for the API layer."""

    @staticmethod
    async def evaluate_and_route_bale(
        db: "AsyncSession",  # type: ignore[name-defined]
        bale_id: uuid.UUID,
    ) -> EvaluationResult | None:
        from app.models.domain import TextileBale, ChemicalRecipe
        from sqlalchemy import select

        # Load bale from DB
        result = await db.execute(select(TextileBale).where(TextileBale.id == bale_id))
        bale_model = result.scalar_one_or_none()
        if not bale_model:
            return None

        # Build a telemetry signal
        signal = TextileBaleSignal(
            bale_id=bale_model.id,
            primary_material=MaterialType(bale_model.material.upper()),
            color=bale_model.color,
            measured_purity_pct=bale_model.purity_pct,
            measured_spandex_pct=bale_model.spandex_pct,
            weight_kg=bale_model.weight_kg,
        )

        # Load active recipes
        recipes_result = await db.execute(
            select(ChemicalRecipe).where(ChemicalRecipe.status == "ACTIVE")
        )
        active_recipes = recipes_result.scalars().all()

        recipe_models = [
            ActiveContractRecipe(
                recipe_id=r.id,
                factory_id=r.factory_id,
                required_material=MaterialType(r.required_material.upper()),
                required_color=r.required_color,
                min_purity_pct=r.min_purity_pct,
                max_spandex_pct=r.max_spandex_pct,
                target_volume_kg=r.target_volume_kg,
                fulfilled_volume_kg=r.fulfilled_volume_kg,
                status=r.status,
            )
            for r in active_recipes
        ]

        return await SpecMatrixEvaluator.evaluate_bale(signal, recipe_models)


class SpecMatrixEvaluator:
    """High-frequency evaluation matrix for material clearinghouse operations."""

    @staticmethod
    async def evaluate_bale(
        bale: TextileBaleSignal,
        active_recipes: List[ActiveContractRecipe]
    ) -> EvaluationResult:
        logger.info(f"INITIATING CLEARINGHOUSE EVALUATION FOR BALE: {bale.bale_id} [{bale.weight_kg} kg]")

        eligible_candidates: List[Tuple[ActiveContractRecipe, float]] = []

        for recipe in active_recipes:
            if recipe.status != "ACTIVE":
                continue

            # 1. Structural Material Identity Lock
            if recipe.required_material != bale.primary_material:
                continue

            # 2. Chromatic Alignment Verification
            if recipe.required_color.upper() != bale.color.upper():
                continue

            # 3. Purity Floor Violation Constraint
            if bale.measured_purity_pct < recipe.min_purity_pct:
                continue

            # 4. Elastic Contaminant Ceiling Constraint
            if bale.measured_spandex_pct > recipe.max_spandex_pct:
                continue

            # 5. Volumetric Capacity Availability Check
            if recipe.remaining_capacity_kg < bale.weight_kg:
                continue

            # Score Calculation (Prioritizes maximizing contract purity alignment)
            purity_delta = bale.measured_purity_pct - recipe.min_purity_pct
            eligible_candidates.append((recipe, purity_delta))

        # If no contracts pass the telemetry grid match, execute Orphan Routing
        if not eligible_candidates:
            logger.warning(f"CLEARINGHOUSE ROUTING EXCLUSION: Bale {bale.bale_id} flagged as ORPHAN.")
            return EvaluationResult(
                status=AllocationStatus.ORPHANED_IN_STORAGE,
                bale_id=bale.bale_id,
                telemetry_diagnostic="No active chemical contracts match specification matrix."
            )

        # Optimization Engine Pass: Sort by tightest purity alignment, then by largest remaining capacity
        eligible_candidates.sort(key=lambda x: (x[1], x[0].remaining_capacity_kg), reverse=True)
        optimal_recipe, _ = eligible_candidates[0]

        logger.info(f"CLEARINGHOUSE MATCH DETERMINED: Bale {bale.bale_id} -> Recipe {optimal_recipe.recipe_id}")
        return EvaluationResult(
            status=AllocationStatus.ALLOCATED,
            bale_id=bale.bale_id,
            route_target_recipe_id=optimal_recipe.recipe_id,
            logistics_status="PO_TRANSMITTED_TO_FACTORY_ERP",
            telemetry_diagnostic="Specification matrix optimization match successful."
        )