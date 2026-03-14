import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.review import Review
from backend.models.user import User
from backend.schemas.review import ReviewOut
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/prs/{pr_id}/reviews", tags=["reviews"])


@router.get("", response_model=list[ReviewOut])
async def get_reviews(
    pr_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list:
    result = await db.execute(
        select(Review).where(Review.pr_id == pr_id).order_by(Review.position)
    )
    return result.scalars().all()
