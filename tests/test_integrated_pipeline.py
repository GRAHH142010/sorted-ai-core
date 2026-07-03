"""Integration tests for the ClearinghouseOrchestrationPipeline.

Tests the complete end-to-end pipeline combining:
- Bale evaluation through SpecMatrixEvaluator
- Outbox event staging within the same transaction
- Atomic commit behavior
"""
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.clearinghouse import (
    TextileBaleSignal,
    ActiveContractRecipe,
    MaterialType,
    AllocationStatus,
)
from app.services.clearinghouse_pipeline import ClearinghouseOrchestrationPipeline
from app.models.outbox import OutboxEvent, OutboxStatus


@pytest.mark.asyncio
async def test_integrated_evaluation_and_outbox_staging_flow(db_session: AsyncSession):
    """
    Verifies that running a bale through the evaluator correctly hooks 
    and stages a pending record into the outbox system.
    """
    # 1. Arrange system conditions
    factory_id = uuid.uuid4()
    active_contracts = [
        ActiveContractRecipe(
            factory_id=factory_id,
            required_material=MaterialType.POLYESTER,
            required_color="BLUE",
            min_purity_pct=98.0,
            max_spandex_pct=1.0,
            target_volume_kg=5000.0,
            fulfilled_volume_kg=1000.0
        )
    ]
    
    high_grade_polyester_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.POLYESTER,
        color="BLUE",
        measured_purity_pct=99.2,
        measured_spandex_pct=0.2,
        weight_kg=450.0
    )
    
    # 2. Act inside the database tracking scope
    pipeline_result = await ClearinghouseOrchestrationPipeline.process_and_stage_bale(
        db_session=db_session,
        bale=high_grade_polyester_bale,
        active_recipes=active_contracts
    )
    
    # Commit the transaction to the database to ensure constraints hold true
    await db_session.commit()
    
    # 3. Assert deep state correctness
    assert pipeline_result["evaluation"].status == AllocationStatus.ALLOCATED
    
    # Query the outbox table directly to verify persistence
    staged_event = await db_session.get(OutboxEvent, pipeline_result["staged_event_id"])
    assert staged_event is not None
    assert staged_event.event_type == "BALE_ALLOCATED_TO_FACTORY"
    assert staged_event.status == OutboxStatus.PENDING
    assert staged_event.payload["weight_kg"] == 450.0


@pytest.mark.asyncio
async def test_orphan_bale_stages_correct_outbox_event(db_session: AsyncSession):
    """
    Verifies that orphaned bales (no matching contracts) are correctly
    staged with the appropriate outbox event type.
    """
    # Arrange: Create active contracts that won't match the bale
    factory_id = uuid.uuid4()
    active_contracts = [
        ActiveContractRecipe(
            factory_id=factory_id,
            required_material=MaterialType.COTTON,  # Different material
            required_color="BLUE",
            min_purity_pct=98.0,
            max_spandex_pct=1.0,
            target_volume_kg=5000.0,
            fulfilled_volume_kg=1000.0
        )
    ]
    
    # Create a polyester bale that won't match the cotton contract
    polyester_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.POLYESTER,
        color="BLUE",
        measured_purity_pct=99.2,
        measured_spandex_pct=0.2,
        weight_kg=450.0
    )
    
    # Act
    pipeline_result = await ClearinghouseOrchestrationPipeline.process_and_stage_bale(
        db_session=db_session,
        bale=polyester_bale,
        active_recipes=active_contracts
    )
    
    await db_session.commit()
    
    # Assert
    assert pipeline_result["evaluation"].status == AllocationStatus.ORPHANED_IN_STORAGE
    
    staged_event = await db_session.get(OutboxEvent, pipeline_result["staged_event_id"])
    assert staged_event is not None
    assert staged_event.event_type == "BALE_ROUTED_TO_ORPHAN_STORAGE"
    assert staged_event.status == OutboxStatus.PENDING
    assert staged_event.payload["status"] == "ORPHANED_IN_STORAGE"


@pytest.mark.asyncio
async def test_pipeline_preserves_evaluation_payload(db_session: AsyncSession):
    """
    Verifies that the outbox event payload correctly captures all
    evaluation result details.
    """
    factory_id = uuid.uuid4()
    active_contracts = [
        ActiveContractRecipe(
            factory_id=factory_id,
            required_material=MaterialType.COTTON,
            required_color="WHITE",
            min_purity_pct=90.0,
            max_spandex_pct=5.0,
            target_volume_kg=5000.0,
            fulfilled_volume_kg=1000.0
        )
    ]
    
    test_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.COTTON,
        color="WHITE",
        measured_purity_pct=95.5,
        measured_spandex_pct=2.5,
        weight_kg=750.0
    )
    
    pipeline_result = await ClearinghouseOrchestrationPipeline.process_and_stage_bale(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_contracts
    )
    
    await db_session.commit()
    
    staged_event = await db_session.get(OutboxEvent, pipeline_result["staged_event_id"])
    
    # Verify payload structure and content
    assert staged_event.payload["bale_id"] == str(test_bale.bale_id)
    assert staged_event.payload["weight_kg"] == 750.0
    assert staged_event.payload["status"] == "ALLOCATED"
    assert "timestamp" in staged_event.payload
    assert "target_recipe_id" in staged_event.payload
    assert "diagnostic" in staged_event.payload
    assert staged_event.payload["diagnostic"] == "Specification matrix optimization match successful."


@pytest.mark.asyncio
async def test_pipeline_transaction_rollback(db_session: AsyncSession):
    """
    Verifies that if the transaction is rolled back, both the evaluation
    result and outbox event are not persisted to the database.
    """
    factory_id = uuid.uuid4()
    active_contracts = [
        ActiveContractRecipe(
            factory_id=factory_id,
            required_material=MaterialType.POLYESTER,
            required_color="BLUE",
            min_purity_pct=98.0,
            max_spandex_pct=1.0,
            target_volume_kg=5000.0,
            fulfilled_volume_kg=1000.0
        )
    ]
    
    test_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.POLYESTER,
        color="BLUE",
        measured_purity_pct=99.2,
        measured_spandex_pct=0.2,
        weight_kg=450.0
    )
    
    pipeline_result = await ClearinghouseOrchestrationPipeline.process_and_stage_bale(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_contracts
    )
    
    # Rollback instead of commit
    await db_session.rollback()
    
    # Verify that the outbox event was NOT persisted
    staged_event = await db_session.get(OutboxEvent, pipeline_result["staged_event_id"])
    assert staged_event is None


@pytest.mark.asyncio
async def test_pipeline_multiple_bales_in_single_transaction(db_session: AsyncSession):
    """
    Verifies that multiple bales can be processed and staged within
    a single transaction, maintaining atomicity.
    """
    factory_id = uuid.uuid4()
    active_contracts = [
        ActiveContractRecipe(
            factory_id=factory_id,
            required_material=MaterialType.COTTON,
            required_color="WHITE",
            min_purity_pct=90.0,
            max_spandex_pct=5.0,
            target_volume_kg=10000.0,
            fulfilled_volume_kg=0.0
        )
    ]
    
    # Process multiple bales
    bales = []
    staged_event_ids = []
    
    for i in range(3):
        bale = TextileBaleSignal(
            bale_id=uuid.uuid4(),
            primary_material=MaterialType.COTTON,
            color="WHITE",
            measured_purity_pct=95.0,
            measured_spandex_pct=2.0,
            weight_kg=500.0 + i * 100
        )
        bales.append(bale)
        
        result = await ClearinghouseOrchestrationPipeline.process_and_stage_bale(
            db_session=db_session,
            bale=bale,
            active_recipes=active_contracts
        )
        staged_event_ids.append(result["staged_event_id"])
    
    # Commit all at once
    await db_session.commit()
    
    # Verify all events were persisted
    for event_id in staged_event_ids:
        event = await db_session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.status == OutboxStatus.PENDING
        assert event.event_type == "BALE_ALLOCATED_TO_FACTORY"


@pytest.mark.asyncio
async def test_pipeline_event_timestamps_are_set(db_session: AsyncSession):
    """
    Verifies that created_at timestamp is automatically set on outbox events.
    """
    factory_id = uuid.uuid4()
    active_contracts = [
        ActiveContractRecipe(
            factory_id=factory_id,
            required_material=MaterialType.POLYESTER,
            required_color="RED",
            min_purity_pct=95.0,
            max_spandex_pct=2.0,
            target_volume_kg=3000.0,
            fulfilled_volume_kg=500.0
        )
    ]
    
    test_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.POLYESTER,
        color="RED",
        measured_purity_pct=97.0,
        measured_spandex_pct=1.0,
        weight_kg=600.0
    )
    
    pipeline_result = await ClearinghouseOrchestrationPipeline.process_and_stage_bale(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_contracts
    )
    
    await db_session.commit()
    
    staged_event = await db_session.get(OutboxEvent, pipeline_result["staged_event_id"])
    
    # Verify timestamps
    assert staged_event.created_at is not None
    assert staged_event.processed_at is None  # Not processed yet
    assert staged_event.retry_count == 0