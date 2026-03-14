import json
import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.annotation import Annotation
from backend.models.pr import PR, PRStatus
from backend.models.review import Review
from backend.models.user import User
from backend.services.dataset import export_dataset
from backend.utils.auth import hash_password


@pytest_asyncio.fixture
async def annotated_pr(db_session: AsyncSession):
    pr = PR(
        id=uuid.uuid4(),
        repo="test/repo",
        pr_number=10,
        title="Add caching layer",
        author="dev1",
        base_branch="main",
        head_branch="feature/cache",
        diff="diff --git a/cache.py b/cache.py\n+class Cache:\n+    pass",
        pr_url="https://github.com/test/repo/pull/10",
        status=PRStatus.ready,
    )
    db_session.add(pr)
    await db_session.flush()

    review_a = Review(
        id=uuid.uuid4(),
        pr_id=pr.id,
        position=0,
        model="gemini-2.0-flash",
        prompt_version=1,
        content="The caching implementation looks solid. Consider adding TTL.",
        token_count=200,
    )
    review_b = Review(
        id=uuid.uuid4(),
        pr_id=pr.id,
        position=1,
        model="gemini-2.0-flash",
        prompt_version=2,
        content="Cache invalidation strategy is missing. Add eviction policy.",
        token_count=180,
    )
    db_session.add_all([review_a, review_b])
    await db_session.flush()

    user1 = User(
        id=uuid.uuid4(),
        username="annotator1",
        hashed_password=hash_password("pass1"),
    )
    user2 = User(
        id=uuid.uuid4(),
        username="annotator2",
        hashed_password=hash_password("pass2"),
    )
    db_session.add_all([user1, user2])
    await db_session.flush()

    ann1 = Annotation(
        id=uuid.uuid4(),
        pr_id=pr.id,
        annotator_id=user1.id,
        preferred_id=review_a.id,
        rejected_id=review_b.id,
        both_bad=False,
        notes="A is more actionable",
        time_spent_sec=60,
    )
    ann2 = Annotation(
        id=uuid.uuid4(),
        pr_id=pr.id,
        annotator_id=user2.id,
        preferred_id=review_a.id,
        rejected_id=review_b.id,
        both_bad=False,
        notes="A covers edge cases",
        time_spent_sec=45,
    )
    db_session.add_all([ann1, ann2])
    await db_session.commit()

    return pr, review_a, review_b


@pytest.mark.asyncio
async def test_export_raw_format(db_session: AsyncSession, annotated_pr):
    pr, review_a, review_b = annotated_pr

    lines = await export_dataset(db_session, min_annotations=2, fmt="raw")

    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["repo"] == "test/repo"
    assert record["pr_number"] == 10
    assert len(record["candidates"]) == 2
    assert len(record["annotations"]) == 2
    assert record["majority_preferred_position"] == 0
    assert record["agreement_rate"] == 1.0


@pytest.mark.asyncio
async def test_export_openai_format(db_session: AsyncSession, annotated_pr):
    pr, review_a, _ = annotated_pr

    lines = await export_dataset(db_session, min_annotations=2, fmt="openai")

    assert len(lines) == 1
    record = json.loads(lines[0])
    assert "messages" in record
    assert len(record["messages"]) == 2
    assert record["messages"][0]["role"] == "user"
    assert record["messages"][1]["role"] == "assistant"
    assert record["messages"][1]["content"] == review_a.content


@pytest.mark.asyncio
async def test_export_anthropic_format(db_session: AsyncSession, annotated_pr):
    pr, review_a, review_b = annotated_pr

    lines = await export_dataset(db_session, min_annotations=2, fmt="anthropic")

    assert len(lines) == 1
    record = json.loads(lines[0])
    assert "prompt" in record
    assert "chosen" in record
    assert "rejected" in record
    assert record["chosen"] == review_a.content
    assert record["rejected"] == review_b.content


@pytest.mark.asyncio
async def test_export_skips_under_annotated_prs(db_session: AsyncSession):
    pr = PR(
        id=uuid.uuid4(),
        repo="test/empty",
        pr_number=99,
        title="Unannotated PR",
        author="dev",
        base_branch="main",
        head_branch="feat",
        diff="some diff",
        pr_url="https://github.com/test/empty/pull/99",
        status=PRStatus.ready,
    )
    db_session.add(pr)
    await db_session.commit()

    lines = await export_dataset(db_session, min_annotations=2, fmt="raw")

    assert len(lines) == 0


@pytest.mark.asyncio
async def test_export_raw_contains_diff(db_session: AsyncSession, annotated_pr):
    pr, _, _ = annotated_pr

    lines = await export_dataset(db_session, min_annotations=2, fmt="raw")

    record = json.loads(lines[0])
    assert "diff --git" in record["diff"]


@pytest.mark.asyncio
async def test_export_openai_skips_low_agreement(db_session: AsyncSession):
    pr = PR(
        id=uuid.uuid4(),
        repo="test/disagree",
        pr_number=50,
        title="Controversial PR",
        author="dev",
        base_branch="main",
        head_branch="feat",
        diff="diff content",
        pr_url="https://github.com/test/disagree/pull/50",
        status=PRStatus.ready,
    )
    db_session.add(pr)
    await db_session.flush()

    r0 = Review(id=uuid.uuid4(), pr_id=pr.id, position=0, model="m", prompt_version=1, content="R0", token_count=10)
    r1 = Review(id=uuid.uuid4(), pr_id=pr.id, position=1, model="m", prompt_version=2, content="R1", token_count=10)
    db_session.add_all([r0, r1])
    await db_session.flush()

    u1 = User(id=uuid.uuid4(), username="u_dis_1", hashed_password=hash_password("p"))
    u2 = User(id=uuid.uuid4(), username="u_dis_2", hashed_password=hash_password("p"))
    u3 = User(id=uuid.uuid4(), username="u_dis_3", hashed_password=hash_password("p"))
    db_session.add_all([u1, u2, u3])
    await db_session.flush()

    a1 = Annotation(id=uuid.uuid4(), pr_id=pr.id, annotator_id=u1.id, preferred_id=r0.id, rejected_id=r1.id, both_bad=False)
    a2 = Annotation(id=uuid.uuid4(), pr_id=pr.id, annotator_id=u2.id, preferred_id=r1.id, rejected_id=r0.id, both_bad=False)
    a3 = Annotation(id=uuid.uuid4(), pr_id=pr.id, annotator_id=u3.id, preferred_id=r1.id, rejected_id=r0.id, both_bad=False)
    db_session.add_all([a1, a2, a3])
    await db_session.commit()

    raw_lines = await export_dataset(db_session, min_annotations=2, fmt="raw")
    assert len(raw_lines) == 1

    openai_lines = await export_dataset(db_session, min_annotations=2, fmt="openai")
    assert len(openai_lines) == 1
    record = json.loads(openai_lines[0])
    assert record["messages"][1]["content"] == "R1"
