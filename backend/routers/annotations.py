from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.annotation import Annotation
from backend.models.review import Review
from backend.models.user import User
from backend.schemas.annotation import AnnotationCreate, AnnotationOut, AnnotationStats
from backend.utils.auth import get_current_user

router = APIRouter(prefix="/annotations", tags=["annotations"])


@router.post("", response_model=AnnotationOut, status_code=201)
async def create_annotation(
    body: AnnotationCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Annotation:
    if not body.both_bad and not body.preferred_id:
        raise HTTPException(status_code=400, detail="Must select a preferred review or mark both as bad")

    if body.preferred_id:
        result = await db.execute(select(Review).where(Review.id == body.preferred_id))
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Preferred review not found")

    if body.rejected_id:
        result = await db.execute(select(Review).where(Review.id == body.rejected_id))
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Rejected review not found")

    existing = await db.execute(
        select(Annotation).where(
            Annotation.pr_id == body.pr_id, Annotation.annotator_id == user.id
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="You already annotated this PR")

    annotation = Annotation(
        pr_id=body.pr_id,
        annotator_id=user.id,
        preferred_id=body.preferred_id if not body.both_bad else None,
        rejected_id=body.rejected_id if not body.both_bad else None,
        both_bad=body.both_bad,
        notes=body.notes,
        time_spent_sec=body.time_spent_sec,
    )
    db.add(annotation)
    await db.commit()
    await db.refresh(annotation)
    return annotation


@router.get("/mine", response_model=list[AnnotationOut])
async def my_annotations(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list:
    result = await db.execute(
        select(Annotation).where(Annotation.annotator_id == user.id).order_by(Annotation.created_at.desc())
    )
    return result.scalars().all()


@router.get("/stats", response_model=list[AnnotationStats])
async def annotation_stats(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list:
    result = await db.execute(
        select(
            Annotation.pr_id,
            func.count(Annotation.id).label("annotation_count"),
        )
        .group_by(Annotation.pr_id)
    )
    rows = result.all()

    stats = []
    for row in rows:
        stats.append(AnnotationStats(
            pr_id=row.pr_id,
            annotation_count=row.annotation_count,
            agreement_rate=None,
        ))
    return stats
