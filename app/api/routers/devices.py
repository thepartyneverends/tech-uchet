from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role
from app.core import equipment_processor

router = APIRouter(prefix="/devices", tags=["Устройства"])


@router.get("/")
def get_registry(role: str = Depends(get_current_role)):
    return equipment_processor.get_registry()


@router.get("/models")
def get_models(role: str = Depends(get_current_role)):
    return equipment_processor.get_models()


@router.get("/{device_id}")
def devices(device_id: int, role: str = Depends(get_current_role)):
    return equipment_processor.get_cabinet(device_id=device_id)
