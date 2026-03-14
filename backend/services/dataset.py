import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.models.annotation import Annotation
from backend.models.pr import PR, PRStatus
from backend.models.review import Review
from backend.utils.kappa import cohens_kappa

logger = logging.getLogger(__name__)


class DatasetServiceError(Exception):
    pass


async def get_dataset_stats(db: AsyncSession) -> dict:
    total_prs = (await db.execute(select(func.count(PR.id)))).scalar() or 0
    ready_prs = (await db.execute(select(func.count(PR.id)).where(PR.status == PRStatus.ready))).scalar() or 0

    annotated_subq = (
        select(Annotation.pr_id)
        .group_by(Annotation.pr_id)
        .having(func.count(Annotation.id) >= 2)
        .subquery()
    )
    annotated_count = (await db.execute(select(func.count()).select_from(annotated_subq))).scalar() or 0

    kappa = await compute_kappa(db)

    return {
        "total_prs": total_prs,
        "ready_prs": ready_prs,
        "annotated_prs": annotated_count,
        "pending_annotation": ready_prs - annotated_count,
        "kappa": kappa,
    }


async def compute_kappa(db: AsyncSession) -> float | None:
    result = await db.execute(
        select(Annotation).where(Annotation.both_bad == False).options(selectinload(Annotation.preferred))  # noqa: E712
    )
    annotations = result.scalars().all()

    annotations_by_pr: dict[str, list[int]] = {}
    for ann in annotations:
        if ann.preferred_id is None:
            continue
        pr_key = str(ann.pr_id)
        review_result = await db.execute(select(Review).where(Review.id == ann.preferred_id))
        review = review_result.scalar_one_or_none()
        if review is None:
            continue
        annotations_by_pr.setdefault(pr_key, []).append(review.position)

    return cohens_kappa(annotations_by_pr)


async def export_dataset(db: AsyncSession, min_annotations: int = 2, fmt: str = "raw") -> list[str]:
    result = await db.execute(
        select(PR)
        .where(PR.status == PRStatus.ready)
        .options(selectinload(PR.reviews), selectinload(PR.annotations).selectinload(Annotation.annotator))
    )
    prs = result.scalars().all()

    lines = []
    for pr in prs:
        if len(pr.annotations) < min_annotations:
            continue

        candidates = sorted(pr.reviews, key=lambda r: r.position)
        position_votes: dict[int, int] = {}
        valid_annotations = []

        for ann in pr.annotations:
            if ann.both_bad:
                valid_annotations.append({
                    "annotator": ann.annotator.username,
                    "preferred_position": None,
                    "both_bad": True,
                    "notes": ann.notes,
                    "time_spent_sec": ann.time_spent_sec,
                })
                continue

            if ann.preferred_id:
                pref_review = next((r for r in candidates if r.id == ann.preferred_id), None)
                if pref_review:
                    position_votes[pref_review.position] = position_votes.get(pref_review.position, 0) + 1
                    valid_annotations.append({
                        "annotator": ann.annotator.username,
                        "preferred_position": pref_review.position,
                        "both_bad": False,
                        "notes": ann.notes,
                        "time_spent_sec": ann.time_spent_sec,
                    })

        non_bad = [a for a in valid_annotations if not a["both_bad"]]
        if non_bad and position_votes:
            majority_pos = max(position_votes, key=position_votes.get)
            agreement = position_votes[majority_pos] / len(non_bad) if non_bad else 0
        else:
            majority_pos = None
            agreement = 0

        record = {
            "id": str(pr.id),
            "repo": pr.repo,
            "pr_number": pr.pr_number,
            "pr_url": pr.pr_url,
            "diff": pr.diff,
            "candidates": [
                {"id": str(c.id), "position": c.position, "model": c.model, "content": c.content}
                for c in candidates
            ],
            "annotations": valid_annotations,
            "majority_preferred_position": majority_pos,
            "agreement_rate": agreement,
            "exported_at": datetime.now(timezone.utc).isoformat(),
        }

        if fmt == "raw":
            lines.append(json.dumps(record))
        elif fmt == "openai":
            if agreement >= 0.6 and majority_pos is not None:
                chosen = next((c for c in candidates if c.position == majority_pos), None)
                if chosen:
                    lines.append(json.dumps({
                        "messages": [
                            {"role": "user", "content": f"Review this PR diff:\n\n{pr.diff}"},
                            {"role": "assistant", "content": chosen.content},
                        ]
                    }))
        elif fmt == "anthropic":
            if majority_pos is not None and len(candidates) >= 2:
                chosen = next((c for c in candidates if c.position == majority_pos), None)
                rejected_candidates = [c for c in candidates if c.position != majority_pos]
                rejected = rejected_candidates[0] if rejected_candidates else None
                if chosen and rejected:
                    lines.append(json.dumps({
                        "prompt": f"Review this PR diff:\n\n{pr.diff}",
                        "chosen": chosen.content,
                        "rejected": rejected.content,
                    }))

    return lines
