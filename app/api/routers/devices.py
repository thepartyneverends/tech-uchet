from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role
from app.core import equipment_processor
from app.core.equipment import set_ip, set_parameters
from app.models.equipment import DeviceAddress, DeviceParameters
from app.models.response import ActionResponse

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


@router.post("/{device_id}/ip", response_model=ActionResponse)
def save_ip(device_id: int, address: DeviceAddress, role: str = Depends(get_current_role)):
    return set_ip(device_id, address, role)


@router.post("/{device_id}/parameters", response_model=ActionResponse)
def save_parameters(device_id: int, params: DeviceParameters, role: str = Depends(get_current_role)):
    return set_parameters(device_id, params, role)
