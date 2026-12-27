from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_current_role
from app.core.data_loader import get_events
from app.models.response import EventResponse

router = APIRouter(prefix="/events", tags=["Журнал"])


@router.get("/", response_model=list[EventResponse])
def get_events_list(
    limit: int = Query(100, ge=1, le=100),
    offset: int = Query(0, ge=0),
    role: str = Depends(get_current_role)
):
    return get_events(limit, offset)
