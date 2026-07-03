"""Factory ERP integration endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.models.domain import ChemicalRecipe, RecipeStatus

router = APIRouter(prefix="/recipes", tags=["Factory ERP"])


class RecipeCreateSchema(BaseModel):
    factory_id: UUID
    required_material: str
    required_color: str
    min_purity_pct: float = Field(..., ge=0, le=100)
    max_spandex_pct: float = Field(..., ge=0, le=100)
    target_volume_kg: float = Field(..., gt=0)


class RecipeOutSchema(BaseModel):
    id: UUID
    factory_id: UUID
    required_material: str
    required_color: str
    min_purity_pct: float
    max_spandex_pct: float
    target_volume_kg: float
    fulfilled_volume_kg: float
    status: RecipeStatus

    class Config:
        from_attributes = True


@router.post("/", response_model=RecipeOutSchema, status_code=status.HTTP_201_CREATED)
async def create_recipe(
    payload: RecipeCreateSchema,
    db: AsyncSession = Depends(get_db_session),
):
    recipe = ChemicalRecipe(
        factory_id=payload.factory_id,
        required_material=payload.required_material,
        required_color=payload.required_color,
        min_purity_pct=payload.min_purity_pct,
        max_spandex_pct=payload.max_spandex_pct,
        target_volume_kg=payload.target_volume_kg,
    )
    db.add(recipe)
    await db.commit()
    await db.refresh(recipe)
    return recipe


@router.get("/", response_model=list[RecipeOutSchema])
async def list_recipes(db: AsyncSession = Depends(get_db_session)):
    from sqlalchemy import select

    result = await db.execute(select(ChemicalRecipe).order_by(ChemicalRecipe.created_at.desc()))
    return result.scalars().all()
