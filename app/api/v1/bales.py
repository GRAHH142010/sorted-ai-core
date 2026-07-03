"""Sorter ingest webhooks.

Translates domain exceptions from the service layer into HTTP status codes
via a centralized FastAPI exception handler registered in app/main.py.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.models.domain import TextileBale
from app.services.clearinghouse import ClearinghouseEngine

router = APIRouter(prefix="/bales", tags=["Sorting Automation"])


class BaleIngestSchema(BaseModel):
    facility_id: UUID
    weight_kg: float = Field(..., gt=0)
    material: str
    color: str
    purity_pct: float = Field(..., ge=0, le=100)
    spandex_pct: float = Field(..., ge=0, le=100)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_and_route_bale(
    payload: BaleIngestSchema,
    db: AsyncSession = Depends(get_db_session),
):
    # Create the bale record in the system
    new_bale = TextileBale(
        facility_id=payload.facility_id,
        weight_kg=payload.weight_kg,
        material=payload.material,
        color=payload.color,
        purity_pct=payload.purity_pct,
        spandex_pct=payload.spandex_pct,
    )
    db.add(new_bale)
    await db.flush()  # Instantly yields an auto-generated database UUID

    # Trigger the real-time matching engine. Any domain exception is
    # converted to an HTTP response by the registered exception handler.
    match_result = await ClearinghouseEngine.evaluate_and_route_bale(db, new_bale.id)

    await db.commit()  # Closes atomic write operations safely

    if match_result:
        return {
            "status": "ALLOCATED",
            "bale_id": new_bale.id,
            "route_target_recipe_id": match_result.recipe_id,
            "logistics_status": "PO_TRANSMITTED_TO_FACTORY_ERP",
        }

    return {
        "status": "ORPHANED_IN_STORAGE",
        "bale_id": new_bale.id,
        "detail": "No active chemical contracts match specification matrix.",
    }
