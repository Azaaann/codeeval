import uuid
from datetime import datetime

from pydantic import BaseModel

from backend.models.pr import PRStatus


class PRImportRequest(BaseModel):
    repo: str
    pr_numbers: list[int]


class PRImportResponse(BaseModel):
    task_id: str
    pr_ids: list[uuid.UUID]


class PROut(BaseModel):
    id: uuid.UUID
    repo: str
    pr_number: int
    title: str
    author: str
    base_branch: str
    head_branch: str
    files_changed: int
    additions: int
    deletions: int
    pr_url: str
    merged_at: datetime | None
    fetched_at: datetime
    status: PRStatus
    annotation_count: int = 0

    model_config = {"from_attributes": True}


class PRDetail(PROut):
    diff: str
    reviews: list["ReviewOut"] = []

    model_config = {"from_attributes": True}


from backend.schemas.review import ReviewOut  # noqa: E402

PRDetail.model_rebuild()
