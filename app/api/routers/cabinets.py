from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role
from app.core import equipment_processor

router = APIRouter(prefix="/cabinets", tags=["Электрощиты"])


@router.get("/{cabinet_id}")
def cabinets(cabinet_id: int, role: str = Depends(get_current_role)):
    return equipment_processor.get_cabinet(cabinet_id=cabinet_id)
