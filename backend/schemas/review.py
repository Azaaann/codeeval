import uuid
from datetime import datetime

from pydantic import BaseModel


class ReviewOut(BaseModel):
    id: uuid.UUID
    pr_id: uuid.UUID
    position: int
    model: str
    prompt_version: int
    content: str
    generated_at: datetime
    token_count: int

    model_config = {"from_attributes": True}
