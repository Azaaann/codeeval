from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.user import User
from backend.services.dataset import export_dataset, get_dataset_stats
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/dataset", tags=["dataset"])


@router.get("/export")
async def export(
    min_annotations: int = Query(2, ge=1),
    format: str = Query("raw", pattern="^(raw|openai|anthropic)$"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PlainTextResponse:
    lines = await export_dataset(db, min_annotations=min_annotations, fmt=format)
    content = "\n".join(lines) + "\n" if lines else ""
    return PlainTextResponse(
        content=content,
        media_type="application/x-jsonlines",
        headers={"Content-Disposition": "attachment; filename=dataset.jsonl"},
    )


@router.get("/stats")
async def stats(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    return await get_dataset_stats(db)
