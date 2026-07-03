"""Integration tests for the OutboxWorker service.

Tests the complete outbox event processing pipeline including:
- Event creation and seeding
- Event processing and status updates
- Error handling and retry logic
"""
import uuid
from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.outbox import OutboxEvent, OutboxStatus
from app.services.outbox_worker import OutboxWorker


@pytest.mark.asyncio
async def test_process_pending_events_success(db_session: AsyncSession):
    """Test successful processing of a pending outbox event."""
    # Seed a pending outbox event
    event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 150.5
        },
        status=OutboxStatus.PENDING,
        retry_count=0
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    # Verify initial state
    assert event.status == OutboxStatus.PENDING
    assert event.retry_count == 0
    assert event.processed_at is None

    # Process pending events
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Verify processing results
    assert processed_count == 1

    # Verify event was updated
    await db_session.refresh(event)
    assert event.status == OutboxStatus.PROCESSED
    assert event.processed_at is not None
    assert isinstance(event.processed_at, datetime)
    assert event.retry_count == 0  # Should not increment on success


@pytest.mark.asyncio
async def test_process_multiple_pending_events(db_session: AsyncSession):
    """Test processing multiple pending events in a batch."""
    # Seed multiple pending events
    events = []
    for i in range(3):
        event = OutboxEvent(
            event_type="PO_TRANSMITTED",
            payload={
                "bale_id": str(uuid.uuid4()),
                "route_target_recipe_id": str(uuid.uuid4()),
                "weight_kg": 100.0 + i * 10
            },
            status=OutboxStatus.PENDING,
            retry_count=0
        )
        events.append(event)
        db_session.add(event)
    
    await db_session.commit()
    for event in events:
        await db_session.refresh(event)

    # Process all pending events
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Verify all events were processed
    assert processed_count == 3

    # Verify all events were updated
    for event in events:
        await db_session.refresh(event)
        assert event.status == OutboxStatus.PROCESSED
        assert event.processed_at is not None
        assert event.retry_count == 0


@pytest.mark.asyncio
async def test_process_no_pending_events(db_session: AsyncSession):
    """Test processing when no pending events exist."""
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Should return 0 when no events to process
    assert processed_count == 0


@pytest.mark.asyncio
async def test_process_failed_event_with_retries_available(db_session: AsyncSession):
    """Test that failed events with retry_count < 3 are reprocessed."""
    # Seed a failed event with retry_count = 1
    event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 200.0
        },
        status=OutboxStatus.FAILED,
        retry_count=1
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    # Process events (should retry this failed event)
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Verify the event was successfully processed on retry
    assert processed_count == 1
    await db_session.refresh(event)
    assert event.status == OutboxStatus.PROCESSED
    assert event.processed_at is not None
    assert event.retry_count == 1  # Should not increment on successful retry


@pytest.mark.asyncio
async def test_failed_event_exceeds_max_retries(db_session: AsyncSession):
    """Test that failed events with retry_count >= 3 are not reprocessed."""
    # Seed a failed event with retry_count = 3 (max retries reached)
    event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 300.0
        },
        status=OutboxStatus.FAILED,
        retry_count=3
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    # Process events (should skip this event - max retries reached)
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Verify the event was not processed
    assert processed_count == 0
    await db_session.refresh(event)
    assert event.status == OutboxStatus.FAILED
    assert event.retry_count == 3
    assert event.processed_at is None


@pytest.mark.asyncio
async def test_mixed_pending_and_failed_events(db_session: AsyncSession):
    """Test processing a mix of pending and failed events."""
    # Seed one pending event
    pending_event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 100.0
        },
        status=OutboxStatus.PENDING,
        retry_count=0
    )
    
    # Seed one failed event with retries available
    failed_event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 200.0
        },
        status=OutboxStatus.FAILED,
        retry_count=1
    )
    
    # Seed one failed event with max retries reached
    max_retry_event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 300.0
        },
        status=OutboxStatus.FAILED,
        retry_count=3
    )

    db_session.add_all([pending_event, failed_event, max_retry_event])
    await db_session.commit()
    
    for event in [pending_event, failed_event, max_retry_event]:
        await db_session.refresh(event)

    # Process events
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Should process 2 events (pending + failed with retries)
    assert processed_count == 2

    # Verify pending event was processed
    await db_session.refresh(pending_event)
    assert pending_event.status == OutboxStatus.PROCESSED
    assert pending_event.processed_at is not None

    # Verify failed event with retries was processed
    await db_session.refresh(failed_event)
    assert failed_event.status == OutboxStatus.PROCESSED
    assert failed_event.processed_at is not None

    # Verify max retry event was not processed
    await db_session.refresh(max_retry_event)
    assert max_retry_event.status == OutboxStatus.FAILED
    assert max_retry_event.retry_count == 3
    assert max_retry_event.processed_at is None


@pytest.mark.asyncio
async def test_processed_events_not_reprocessed(db_session: AsyncSession):
    """Test that already processed events are not reprocessed."""
    # Seed a processed event
    event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload={
            "bale_id": str(uuid.uuid4()),
            "route_target_recipe_id": str(uuid.uuid4()),
            "weight_kg": 150.0
        },
        status=OutboxStatus.PROCESSED,
        retry_count=0,
        processed_at=datetime.utcnow()
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    original_processed_at = event.processed_at

    # Process events (should skip already processed event)
    worker = OutboxWorker()
    processed_count = await worker.process_pending_events(db_session)

    # Verify the event was not reprocessed
    assert processed_count == 0
    await db_session.refresh(event)
    assert event.status == OutboxStatus.PROCESSED
    assert event.processed_at == original_processed_at
    assert event.retry_count == 0


@pytest.mark.asyncio
async def test_event_payload_preserved(db_session: AsyncSession):
    """Test that event payload is preserved during processing."""
    # Create a specific payload
    test_payload = {
        "bale_id": str(uuid.uuid4()),
        "route_target_recipe_id": str(uuid.uuid4()),
        "weight_kg": 250.75,
        "custom_field": "test_value"
    }

    event = OutboxEvent(
        event_type="PO_TRANSMITTED",
        payload=test_payload,
        status=OutboxStatus.PENDING,
        retry_count=0
    )
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    # Process the event
    worker = OutboxWorker()
    await worker.process_pending_events(db_session)

    # Verify payload was not modified
    await db_session.refresh(event)
    assert event.payload == test_payload
    assert event.payload["weight_kg"] == 250.75
    assert event.payload["custom_field"] == "test_value"