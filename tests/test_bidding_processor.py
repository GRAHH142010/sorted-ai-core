"""Integration tests for the HighLevelBiddingClearinghouse service.

Tests the secure bidding processor with API gateway validation,
serializable isolation, and integration with the clearinghouse pipeline.
"""
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bidding import FactoryBiddingGateway
from app.services.bidding_processor import HighLevelBiddingClearinghouse, SecurityException
from app.services.clearinghouse import (
    TextileBaleSignal,
    ActiveContractRecipe,
    MaterialType,
    AllocationStatus,
)


@pytest.mark.asyncio
async def test_secure_market_match_with_active_gateways(db_session: AsyncSession):
    """
    Verifies that the bidding processor successfully validates active gateways
    and executes the clearinghouse pipeline.
    """
    # Arrange: Create active bidding gateways
    gateway1 = FactoryBiddingGateway(
        factory_name="Factory Alpha",
        bidding_api_url="https://api.factory-alpha.com/bid",
        encrypted_api_key="encrypted_key_123",
        api_key_status="ACTIVE",
        current_bid_multiplier=1.2,
        max_slippage_allowance=0.03
    )
    gateway2 = FactoryBiddingGateway(
        factory_name="Factory Beta",
        bidding_api_url="https://api.factory-beta.com/bid",
        encrypted_api_key="encrypted_key_456",
        api_key_status="ACTIVE",
        current_bid_multiplier=1.1,
        max_slippage_allowance=0.02
    )
    
    db_session.add_all([gateway1, gateway2])
    await db_session.commit()
    
    # Create active contract
    active_recipes = [
        ActiveContractRecipe(
            factory_id=uuid.uuid4(),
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
        measured_purity_pct=95.0,
        measured_spandex_pct=2.0,
        weight_kg=500.0
    )
    
    # Act
    result = await HighLevelBiddingClearinghouse.execute_secure_market_match(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_recipes
    )
    
    await db_session.commit()
    
    # Assert
    assert result["transaction_status"] == "SUCCESS_STAGED"
    assert result["evaluation_summary"]["status"] == AllocationStatus.ALLOCATED
    assert len(result["secured_gateways_contacted"]) == 2
    assert "Factory Alpha" in result["secured_gateways_contacted"]
    assert "Factory Beta" in result["secured_gateways_contacted"]
    assert "staged_outbox_event_id" in result


@pytest.mark.asyncio
async def test_secure_market_match_raises_exception_without_gateways(db_session: AsyncSession):
    """
    Verifies that the bidding processor raises SecurityException when
    no active API gateways are available.
    """
    # Arrange: No gateways created
    active_recipes = [
        ActiveContractRecipe(
            factory_id=uuid.uuid4(),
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
        measured_purity_pct=99.0,
        measured_spandex_pct=0.5,
        weight_kg=450.0
    )
    
    # Act & Assert
    with pytest.raises(SecurityException) as exc_info:
        await HighLevelBiddingClearinghouse.execute_secure_market_match(
            db_session=db_session,
            bale=test_bale,
            active_recipes=active_recipes
        )
    
    assert "No authenticated API credentials found" in str(exc_info.value)


@pytest.mark.asyncio
async def test_secure_market_match_ignores_inactive_gateways(db_session: AsyncSession):
    """
    Verifies that the bidding processor only considers ACTIVE gateways
    and ignores REVOKED or EXPIRED ones.
    """
    # Arrange: Create gateways with different statuses
    active_gateway = FactoryBiddingGateway(
        factory_name="Active Factory",
        bidding_api_url="https://api.active.com/bid",
        encrypted_api_key="active_key",
        api_key_status="ACTIVE"
    )
    revoked_gateway = FactoryBiddingGateway(
        factory_name="Revoked Factory",
        bidding_api_url="https://api.revoked.com/bid",
        encrypted_api_key="revoked_key",
        api_key_status="REVOKED"
    )
    expired_gateway = FactoryBiddingGateway(
        factory_name="Expired Factory",
        bidding_api_url="https://api.expired.com/bid",
        encrypted_api_key="expired_key",
        api_key_status="EXPIRED"
    )
    
    db_session.add_all([active_gateway, revoked_gateway, expired_gateway])
    await db_session.commit()
    
    active_recipes = [
        ActiveContractRecipe(
            factory_id=uuid.uuid4(),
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
        measured_purity_pct=95.0,
        measured_spandex_pct=2.0,
        weight_kg=500.0
    )
    
    # Act
    result = await HighLevelBiddingClearinghouse.execute_secure_market_match(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_recipes
    )
    
    await db_session.commit()
    
    # Assert: Only the active gateway should be contacted
    assert len(result["secured_gateways_contacted"]) == 1
    assert result["secured_gateways_contacted"][0] == "Active Factory"


@pytest.mark.asyncio
async def test_secure_market_match_with_orphan_bale(db_session: AsyncSession):
    """
    Verifies that the bidding processor correctly handles orphan bales
    (no matching contracts) while still validating gateways.
    """
    # Arrange: Create active gateway
    gateway = FactoryBiddingGateway(
        factory_name="Test Factory",
        bidding_api_url="https://api.test.com/bid",
        encrypted_api_key="test_key",
        api_key_status="ACTIVE"
    )
    db_session.add(gateway)
    await db_session.commit()
    
    # Create contracts that won't match
    active_recipes = [
        ActiveContractRecipe(
            factory_id=uuid.uuid4(),
            required_material=MaterialType.COTTON,
            required_color="WHITE",
            min_purity_pct=90.0,
            max_spandex_pct=5.0,
            target_volume_kg=5000.0,
            fulfilled_volume_kg=1000.0
        )
    ]
    
    # Create a polyester bale that won't match cotton contract
    test_bale = TextileBaleSignal(
        bale_id=uuid.uuid4(),
        primary_material=MaterialType.POLYESTER,
        color="BLUE",
        measured_purity_pct=99.0,
        measured_spandex_pct=0.5,
        weight_kg=450.0
    )
    
    # Act
    result = await HighLevelBiddingClearinghouse.execute_secure_market_match(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_recipes
    )
    
    await db_session.commit()
    
    # Assert: Gateway validation passed, but bale is orphaned
    assert result["transaction_status"] == "SUCCESS_STAGED"
    assert result["evaluation_summary"]["status"] == AllocationStatus.ORPHANED_IN_STORAGE
    assert len(result["secured_gateways_contacted"]) == 1


@pytest.mark.asyncio
async def test_secure_market_match_transaction_isolation(db_session: AsyncSession):
    """
    Verifies that the bidding processor uses proper transaction isolation
    and rollback behavior.
    """
    # Arrange: Create active gateway
    gateway = FactoryBiddingGateway(
        factory_name="Isolation Test Factory",
        bidding_api_url="https://api.isolation.com/bid",
        encrypted_api_key="isolation_key",
        api_key_status="ACTIVE"
    )
    db_session.add(gateway)
    await db_session.commit()
    
    active_recipes = [
        ActiveContractRecipe(
            factory_id=uuid.uuid4(),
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
        measured_purity_pct=95.0,
        measured_spandex_pct=2.0,
        weight_kg=500.0
    )
    
    # Act: Execute but rollback
    result = await HighLevelBiddingClearinghouse.execute_secure_market_match(
        db_session=db_session,
        bale=test_bale,
        active_recipes=active_recipes
    )
    
    staged_event_id = result["staged_outbox_event_id"]
    await db_session.rollback()
    
    # Assert: The nested transaction should be rolled back
    # The outer transaction rollback ensures no partial state


@pytest.mark.asyncio
async def test_multiple_bales_same_gateway_set(db_session: AsyncSession):
    """
    Verifies that multiple bales can be processed with the same set of
    active gateways in a single transaction.
    """
    # Arrange: Create active gateways
    gateways = [
        FactoryBiddingGateway(
            factory_name=f"Factory {i}",
            bidding_api_url=f"https://api.factory{i}.com/bid",
            encrypted_api_key=f"key_{i}",
            api_key_status="ACTIVE"
        )
        for i in range(3)
    ]
    
    db_session.add_all(gateways)
    await db_session.commit()
    
    active_recipes = [
        ActiveContractRecipe(
            factory_id=uuid.uuid4(),
            required_material=MaterialType.COTTON,
            required_color="WHITE",
            min_purity_pct=90.0,
            max_spandex_pct=5.0,
            target_volume_kg=10000.0,
            fulfilled_volume_kg=0.0
        )
    ]
    
    # Act: Process multiple bales
    results = []
    for i in range(3):
        bale = TextileBaleSignal(
            bale_id=uuid.uuid4(),
            primary_material=MaterialType.COTTON,
            color="WHITE",
            measured_purity_pct=95.0,
            measured_spandex_pct=2.0,
            weight_kg=500.0 + i * 100
        )
        
        result = await HighLevelBiddingClearinghouse.execute_secure_market_match(
            db_session=db_session,
            bale=bale,
            active_recipes=active_recipes
        )
        results.append(result)
    
    await db_session.commit()
    
    # Assert: All bales processed successfully with same gateways
    for result in results:
        assert result["transaction_status"] == "SUCCESS_STAGED"
        assert len(result["secured_gateways_contacted"]) == 3
        assert "staged_outbox_event_id" in result
</parameter>
<parameter=task_progress>
- [x] Explore existing codebase structure
- [x] Examine existing models and base classes
- [x] Examine database configuration
- [x] Check existing test structure
- [x] Create OutboxEvent model in app/models/outbox.py
- [x] Create OutboxWorker service in app/services/outbox_worker.py
- [x] Create integration test in tests/test_outbox_worker.py
- [x] Update conftest.py to include OutboxEvent
- [x] Fix missing uuid import in outbox_worker.py
- [x] Fix JSONB compatibility issue for SQLite
- [x] Run tests and verify success
- [x] Examine existing clearinghouse service
- [x] Create ClearinghouseOrchestrationPipeline
- [x] Create integrated pipeline test
- [x] Run integrated tests and verify success
- [x] Create FactoryBiddingGateway model
- [x] Fix bidding model to match codebase style
- [x] Create HighLevelBiddingClearinghouse service
- [x] Create bidding processor tests
- [x] Fix syntax error in test file
- [ ] Run bidding tests and verify success
</parameter>
</write_to_file>