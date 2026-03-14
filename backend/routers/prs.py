import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.models.annotation import Annotation
from backend.models.pr import PR, PRStatus
from backend.models.user import User
from backend.schemas.pr import PRImportRequest, PRImportResponse, PROut, PRDetail
from backend.tasks.generate_reviews import generate_reviews_for_pr
from backend.utils.auth import get_current_user, require_admin

router = APIRouter(prefix="/prs", tags=["prs"])


@router.post("/import", response_model=PRImportResponse)
async def import_prs(
    body: PRImportRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    pr_ids = []
    task_ids = []
    for pr_num in body.pr_numbers:
        existing = await db.execute(
            select(PR).where(PR.repo == body.repo, PR.pr_number == pr_num)
        )
        pr = existing.scalar_one_or_none()
        if pr:
            pr_ids.append(pr.id)
        else:
            new_pr = PR(
                repo=body.repo,
                pr_number=pr_num,
                title=f"PR #{pr_num}",
                author="pending",
                base_branch="main",
                head_branch="unknown",
                diff="",
                pr_url=f"https://github.com/{body.repo}/pull/{pr_num}",
                status=PRStatus.pending,
            )
            db.add(new_pr)
            await db.commit()
            await db.refresh(new_pr)
            pr_ids.append(new_pr.id)

        task = generate_reviews_for_pr.delay(body.repo, pr_num)
        task_ids.append(task.id)

    return {"task_id": task_ids[0] if task_ids else "", "pr_ids": pr_ids}


@router.get("", response_model=list[PROut])
async def list_prs(
    status_filter: PRStatus | None = Query(None, alias="status"),
    repo: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list:
    query = select(PR)
    if status_filter:
        query = query.where(PR.status == status_filter)
    if repo:
        query = query.where(PR.repo.ilike(f"%{repo}%"))

    query = query.order_by(PR.fetched_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    prs = result.scalars().all()

    out = []
    for pr in prs:
        ann_count = (await db.execute(
            select(func.count(Annotation.id)).where(Annotation.pr_id == pr.id)
        )).scalar() or 0
        pr_dict = PROut.model_validate(pr).model_dump()
        pr_dict["annotation_count"] = ann_count
        out.append(pr_dict)
    return out


@router.get("/next", response_model=PRDetail | None)
async def next_pr(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PR | None:
    annotated_by_user = select(Annotation.pr_id).where(Annotation.annotator_id == user.id).subquery()

    result = await db.execute(
        select(PR)
        .where(PR.status == PRStatus.ready, PR.id.notin_(select(annotated_by_user)))
        .options(selectinload(PR.reviews))
        .order_by(PR.fetched_at.asc())
        .limit(1)
    )
    pr = result.scalar_one_or_none()
    if not pr:
        return None
    return pr


@router.get("/{pr_id}", response_model=PRDetail)
async def get_pr(
    pr_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PR:
    result = await db.execute(
        select(PR).where(PR.id == pr_id).options(selectinload(PR.reviews))
    )
    pr = result.scalar_one_or_none()
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    return pr


@router.delete("/{pr_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pr(
    pr_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_admin),
) -> None:
    result = await db.execute(select(PR).where(PR.id == pr_id))
    pr = result.scalar_one_or_none()
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    await db.delete(pr)
    await db.commit()
