import uuid
from datetime import datetime

from pydantic import BaseModel


class AnnotationCreate(BaseModel):
    pr_id: uuid.UUID
    preferred_id: uuid.UUID | None = None
    rejected_id: uuid.UUID | None = None
    both_bad: bool = False
    notes: str | None = None
    time_spent_sec: int | None = None


class AnnotationOut(BaseModel):
    id: uuid.UUID
    pr_id: uuid.UUID
    annotator_id: uuid.UUID
    preferred_id: uuid.UUID | None
    rejected_id: uuid.UUID | None
    both_bad: bool
    notes: str | None
    time_spent_sec: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AnnotationStats(BaseModel):
    pr_id: uuid.UUID
    annotation_count: int
    agreement_rate: float | None
