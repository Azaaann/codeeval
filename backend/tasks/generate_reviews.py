import asyncio
import logging
import time
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.config import settings
from backend.models.pr import PR, PRStatus
from backend.models.review import Review
from backend.services.github import fetch_pr_data, GitHubServiceError
from backend.services.llm import generate_review, LLMServiceError
from backend.tasks import celery_app

logger = logging.getLogger(__name__)


async def _import_and_generate(repo: str, pr_number: int) -> uuid.UUID | None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as db:
        try:
            existing = await db.execute(
                select(PR).where(PR.repo == repo, PR.pr_number == pr_number)
            )
            pr = existing.scalar_one_or_none()

            if pr is not None and pr.status == PRStatus.ready:
                existing_reviews = await db.execute(
                    select(Review).where(Review.pr_id == pr.id)
                )
                if existing_reviews.scalars().first() is not None:
                    logger.info("PR %s#%d already has reviews, skipping", repo, pr_number)
                    return pr.id

            try:
                pr_data = fetch_pr_data(repo, pr_number)
            except GitHubServiceError:
                logger.error("Failed to fetch PR %s#%d", repo, pr_number)
                if pr:
                    pr.status = PRStatus.skipped
                    await db.commit()
                return pr.id if pr else None

            if pr is None:
                pr = PR(**pr_data, status=PRStatus.generating)
                db.add(pr)
            else:
                for key, value in pr_data.items():
                    setattr(pr, key, value)
                pr.status = PRStatus.generating

            await db.commit()
            await db.refresh(pr)

            try:
                for position in range(settings.REVIEWS_PER_PR):
                    result = generate_review(pr.title, pr.diff, position)
                    review = Review(
                        pr_id=pr.id,
                        position=position,
                        model=result["model"],
                        prompt_version=result["prompt_version"],
                        content=result["content"],
                        token_count=result["token_count"],
                    )
                    db.add(review)
                    time.sleep(10)

                pr.status = PRStatus.ready
                await db.commit()
                logger.info("Generated %d reviews for PR %s#%d", settings.REVIEWS_PER_PR, repo, pr_number)
                return pr.id

            except LLMServiceError:
                pr.status = PRStatus.skipped
                await db.commit()
                logger.error("Skipped PR %s#%d due to LLM failure", repo, pr_number)
                return pr.id
        finally:
            await engine.dispose()


@celery_app.task(name="generate_reviews_for_pr", rate_limit="2/m")
def generate_reviews_for_pr(repo: str, pr_number: int) -> str | None:
    result = asyncio.run(_import_and_generate(repo, pr_number))
    return str(result) if result else None
