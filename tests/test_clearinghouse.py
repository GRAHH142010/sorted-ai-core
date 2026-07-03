import pytest
import uuid
from app.services.clearinghouse import SpecMatrixEvaluator, TextileBaleSignal, ActiveContractRecipe, MaterialType, AllocationStatus

@pytest.mark.asyncio
async def test_high_fidelity_clearinghouse_allocation():
    # Setup mock active factory registry
    factory_id = uuid.uuid4()
    target_recipe = ActiveContractRecipe(
        factory_id=factory_id,
        required_material=MaterialType.COTTON,
        required_color="WHITE",
        min_purity_pct=90.0,
        max_spandex_pct=5.0,
        target_volume_kg=1000.0,
        fulfilled_volume_kg=200.0
    )

    # Simulate an immaculate high-grade bale rolling through the sensor grid
    perfect_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.COTTON,
        color="WHITE",
        measured_purity_pct=94.5,
        measured_spandex_pct=2.1,
        weight_kg=150.0
    )

    result = await SpecMatrixEvaluator.evaluate_bale(perfect_bale, [target_recipe])

    assert result.status == AllocationStatus.ALLOCATED
    assert result.route_target_recipe_id == target_recipe.recipe_id
    assert result.logistics_status == "PO_TRANSMITTED_TO_FACTORY_ERP"

@pytest.mark.asyncio
async def test_clearinghouse_matrix_rejection_triggers_orphan():
    target_recipe = ActiveContractRecipe(
        factory_id=uuid.uuid4(),
        required_material=MaterialType.COTTON,
        required_color="WHITE",
        min_purity_pct=95.0, # Highly demanding floor
        max_spandex_pct=2.0,
        target_volume_kg=500.0,
        fulfilled_volume_kg=0.0
    )

    # This bale has too much spandex contamination
    contaminated_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.COTTON,
        color="WHITE",
        measured_purity_pct=96.0,
        measured_spandex_pct=4.8, # Fails constraint matrix
        weight_kg=100.0
    )

    result = await SpecMatrixEvaluator.evaluate_bale(contaminated_bale, [target_recipe])

    assert result.status == AllocationStatus.ORPHANED_IN_STORAGE
    assert result.route_target_recipe_id is None