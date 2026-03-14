import uuid
from datetime import datetime

from pydantic import BaseModel

from backend.models.user import UserRole


class UserCreate(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: uuid.UUID
    username: str
    role: UserRole
    created_at: datetime

    model_config = {"from_attributes": True}
