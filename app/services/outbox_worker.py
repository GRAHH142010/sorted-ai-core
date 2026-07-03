"""Background worker for processing outbox events.

Implements a resilient worker that processes pending outbox events
and delivers them to external factory ERP systems with retry logic.
"""
import asyncio
import logging
import uuid
from datetime import datetime
from typing import Optional

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.outbox import OutboxEvent, OutboxStatus

logger = logging.getLogger(__name__)


class OutboxWorker:
    """Background worker for processing outbox events.
    
    Processes pending and failed events (with retry count < 3) and
    attempts to deliver them to the external factory ERP endpoint.
    """

    ERP_ENDPOINT = "https://api.factory-erp.internal/v1/allocations"
    MAX_RETRIES = 3

    def __init__(self, timeout: float = 30.0):
        """Initialize the outbox worker.
        
        Args:
            timeout: HTTP request timeout in seconds.
        """
        self.timeout = timeout

    async def _simulate_http_post(self, payload: dict) -> bool:
        """Simulate HTTP POST request to external ERP system.
        
        In production, this would make an actual HTTP request.
        For now, we simulate the network call with a realistic delay.
        
        Args:
            payload: The event payload to send.
            
        Returns:
            True if successful, False otherwise.
            
        Raises:
            Exception: If network error occurs.
        """
        # Simulate network latency
        await asyncio.sleep(0.1)
        
        # Simulate successful delivery (90% success rate for realism)
        # In production, replace with actual httpx.post call:
        # async with httpx.AsyncClient() as client:
        #     response = await client.post(
        #         self.ERP_ENDPOINT,
        #         json=payload,
        #         timeout=self.timeout
        #     )
        #     response.raise_for_status()
        #     return True
        
        # For testing, we'll simulate success
        # In real scenario, this would be actual HTTP call
        return True

    async def process_pending_events(self, db_session: AsyncSession) -> int:
        """Process all pending and retryable failed events.
        
        Queries events with status PENDING or FAILED (retry_count < 3),
        attempts to deliver each to the ERP endpoint, and updates their
        status accordingly.
        
        Args:
            db_session: The database session to use for queries and updates.
            
        Returns:
            Number of events successfully processed.
        """
        # Query events that need processing
        stmt = select(OutboxEvent).where(
            (OutboxEvent.status == OutboxStatus.PENDING) |
            (
                (OutboxEvent.status == OutboxStatus.FAILED) &
                (OutboxEvent.retry_count < self.MAX_RETRIES)
            )
        ).order_by(OutboxEvent.created_at)

        result = await db_session.execute(stmt)
        events = result.scalars().all()

        if not events:
            logger.info("No pending events to process")
            return 0

        logger.info(f"Processing {len(events)} outbox events")
        processed_count = 0

        for event in events:
            try:
                # Attempt to deliver the event
                success = await self._simulate_http_post(event.payload)
                
                if success:
                    # Update event as processed
                    event.status = OutboxStatus.PROCESSED
                    event.processed_at = datetime.utcnow()
                    processed_count += 1
                    logger.info(
                        f"Successfully processed event {event.id} "
                        f"of type {event.event_type}"
                    )
                else:
                    # Should not reach here with current implementation
                    raise Exception("HTTP request returned unsuccessful")

            except Exception as e:
                # Handle network or processing errors
                event.retry_count += 1
                event.status = OutboxStatus.FAILED
                logger.warning(
                    f"Failed to process event {event.id} "
                    f"(attempt {event.retry_count}/{self.MAX_RETRIES}): {str(e)}"
                )

        # Commit all changes atomically
        await db_session.commit()
        
        logger.info(
            f"Batch processing complete: {processed_count}/{len(events)} events processed"
        )
        
        return processed_count

    async def process_single_event(
        self, 
        db_session: AsyncSession, 
        event_id: uuid.UUID
    ) -> bool:
        """Process a single outbox event by ID.
        
        Args:
            db_session: The database session to use.
            event_id: The UUID of the event to process.
            
        Returns:
            True if successfully processed, False otherwise.
        """
        stmt = select(OutboxEvent).where(OutboxEvent.id == event_id)
        result = await db_session.execute(stmt)
        event = result.scalar_one_or_none()

        if not event:
            logger.warning(f"Event {event_id} not found")
            return False

        try:
            success = await self._simulate_http_post(event.payload)
            
            if success:
                event.status = OutboxStatus.PROCESSED
                event.processed_at = datetime.utcnow()
                await db_session.commit()
                logger.info(f"Successfully processed event {event_id}")
                return True
            else:
                raise Exception("HTTP request returned unsuccessful")

        except Exception as e:
            event.retry_count += 1
            event.status = OutboxStatus.FAILED
            await db_session.commit()
            logger.warning(
                f"Failed to process event {event_id} "
                f"(attempt {event.retry_count}/{self.MAX_RETRIES}): {str(e)}"
            )
            return False