import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.annotation import Annotation
from backend.models.pr import PR, PRStatus
from backend.models.review import Review


@pytest_asyncio.fixture
async def pr_with_reviews(db_session: AsyncSession):
    pr = PR(
        id=uuid.uuid4(),
        repo="test/repo",
        pr_number=1,
        title="Test PR",
        author="tester",
        base_branch="main",
        head_branch="feature",
        diff="diff --git a/test.py",
        pr_url="https://github.com/test/repo/pull/1",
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
        content="Review A content",
        token_count=100,
    )
    review_b = Review(
        id=uuid.uuid4(),
        pr_id=pr.id,
        position=1,
        model="gemini-2.0-flash",
        prompt_version=2,
        content="Review B content",
        token_count=120,
    )
    db_session.add_all([review_a, review_b])
    await db_session.commit()
    await db_session.refresh(pr)

    return pr, review_a, review_b


@pytest.mark.asyncio
async def test_create_annotation(authenticated_client, pr_with_reviews):
    pr, review_a, review_b = pr_with_reviews

    resp = await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "preferred_id": str(review_a.id),
        "rejected_id": str(review_b.id),
        "both_bad": False,
        "notes": "Review A has better suggestions",
        "time_spent_sec": 45,
    })

    assert resp.status_code == 201
    data = resp.json()
    assert data["pr_id"] == str(pr.id)
    assert data["preferred_id"] == str(review_a.id)
    assert data["rejected_id"] == str(review_b.id)
    assert data["both_bad"] is False
    assert data["notes"] == "Review A has better suggestions"


@pytest.mark.asyncio
async def test_create_annotation_both_bad(authenticated_client, pr_with_reviews):
    pr, _, _ = pr_with_reviews

    resp = await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "both_bad": True,
        "notes": "Neither review caught the real issue",
        "time_spent_sec": 30,
    })

    assert resp.status_code == 201
    data = resp.json()
    assert data["both_bad"] is True
    assert data["preferred_id"] is None
    assert data["rejected_id"] is None


@pytest.mark.asyncio
async def test_duplicate_annotation_rejected(authenticated_client, pr_with_reviews):
    pr, review_a, review_b = pr_with_reviews

    resp1 = await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "preferred_id": str(review_a.id),
        "rejected_id": str(review_b.id),
    })
    assert resp1.status_code == 201

    resp2 = await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "preferred_id": str(review_b.id),
        "rejected_id": str(review_a.id),
    })
    assert resp2.status_code == 400
    assert "already annotated" in resp2.json()["detail"]


@pytest.mark.asyncio
async def test_annotation_requires_preference_or_both_bad(authenticated_client, pr_with_reviews):
    pr, _, _ = pr_with_reviews

    resp = await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "both_bad": False,
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_annotation_with_invalid_review_id(authenticated_client, pr_with_reviews):
    pr, _, _ = pr_with_reviews
    fake_id = str(uuid.uuid4())

    resp = await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "preferred_id": fake_id,
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_list_my_annotations(authenticated_client, pr_with_reviews):
    pr, review_a, review_b = pr_with_reviews

    await authenticated_client.post("/api/v1/annotations", json={
        "pr_id": str(pr.id),
        "preferred_id": str(review_a.id),
        "rejected_id": str(review_b.id),
    })

    resp = await authenticated_client.get("/api/v1/annotations/mine")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["pr_id"] == str(pr.id)
