"""Secure bidding and API key contract schema.

Manages external automated trading networks, bidding access endpoints,
and encrypted API credential locks for factory ERP integrations.
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, Float, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain import Base


class FactoryBiddingGateway(Base):
    """
    SQL Schema managing external automated trading networks, 
    bidding access endpoints, and encrypted API credential locks.
    """
    __tablename__ = "factory_bidding_gateways"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    factory_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    
    # Secure endpoints for real-time price bidding and allocation postbacks
    bidding_api_url: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_api_key: Mapped[str] = mapped_column(String(500), nullable=False)  # Master authentication token
    api_key_status: Mapped[str] = mapped_column(String(50), default="ACTIVE", index=True)  # ACTIVE, REVOKED, EXPIRED
    
    # Market mechanics variables
    current_bid_multiplier: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    max_slippage_allowance: Mapped[float] = mapped_column(Float, default=0.02, nullable=False)
    
    is_liquidity_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    last_handshake_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<FactoryBiddingGateway name={self.factory_name} status={self.api_key_status}>"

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
- [ ] Create HighLevelBiddingClearinghouse service
- [ ] Create bidding processor tests
- [ ] Run bidding tests and verify success
</parameter>
</write_to_file>