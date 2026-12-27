from datetime import datetime

from pydantic import BaseModel


class UserResponse(BaseModel):
    role: str
    name: str


class ActionResponse(BaseModel):
    message: str


class EventResponse(BaseModel):
    id: int
    stamp: datetime
    actor: str
    detail: str
