"""Orchestration pipeline combining clearinghouse evaluation with outbox staging.

This service provides the transactional boundary that ensures bale evaluation
and outbox event staging occur within the same ACID transaction, preventing
duplicate or corrupted notifications to external factory ERP systems.
"""
import uuid
import logging
from datetime import datetime
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.clearinghouse import (
    SpecMatrixEvaluator,
    TextileBaleSignal,
    ActiveContractRecipe,
    AllocationStatus,
)
from app.models.outbox import OutboxEvent, OutboxStatus

logger = logging.getLogger("sorted_ai.pipeline")


class ClearinghouseOrchestrationPipeline:
    """
    Orchestrates the transactional boundary combining evaluation matrix execution
    and relational message outbox staging.
    """

    @staticmethod
    async def process_and_stage_bale(
        db_session: AsyncSession,
        bale: TextileBaleSignal,
        active_recipes: List[ActiveContractRecipe]
    ) -> dict:
        """
        Executes material routing logic and stages an atomic outbox event 
        within a shared ACID transaction boundary.

        Args:
            db_session: The async database session for transaction management.
            bale: The textile bale signal to evaluate.
            active_recipes: List of active contract recipes to match against.

        Returns:
            Dictionary containing evaluation result and staged event ID.

        Note:
            This method does NOT commit the transaction. The calling controller
            or route handler must execute db_session.commit() to preserve
            multi-operation transaction chains.
        """
        logger.info(f"STARTING TRANSACTION PIPELINE FOR BALE: {bale.bale_id}")
        
        # 1. Execute the high-velocity specification matrix optimization pass
        evaluation_result = await SpecMatrixEvaluator.evaluate_bale(bale, active_recipes)
        
        # 2. Map the evaluation domain outcome to a structured outbox message
        event_payload = {
            "bale_id": str(bale.bale_id),
            "status": evaluation_result.status.value,
            "weight_kg": bale.weight_kg,
            "timestamp": datetime.utcnow().isoformat(),
            "target_recipe_id": str(evaluation_result.route_target_recipe_id) if evaluation_result.route_target_recipe_id else None,
            "diagnostic": evaluation_result.telemetry_diagnostic
        }
        
        # Determine specific routing category for external messaging brokers
        event_type = "BALE_ALLOCATED_TO_FACTORY" if evaluation_result.status == AllocationStatus.ALLOCATED else "BALE_ROUTED_TO_ORPHAN_STORAGE"
        
        # 3. Instantiate the outbox entity record inside the current session unit-of-work
        outbox_entry = OutboxEvent(
            id=uuid.uuid4(),
            event_type=event_type,
            payload=event_payload,
            status=OutboxStatus.PENDING,
            retry_count=0,
            created_at=datetime.utcnow()
        )
        
        # Stage the record into the active SQLAlchemy tracking context
        db_session.add(outbox_entry)
        
        # Note: We do NOT execute db_session.commit() here! 
        # The calling controller or route handler handles the commit to preserve multi-operation transaction chains.
        logger.info(f"PIPELINE SUCCESS: Staged outbox event {outbox_entry.id} for bale {bale.bale_id}")
        
        return {
            "evaluation": evaluation_result,
            "staged_event_id": outbox_entry.id
        }