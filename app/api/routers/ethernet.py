from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role
from app.core.ethernet import update_connection
from app.models.equipment import EthernetForm
from app.models.response import ActionResponse

router = APIRouter(prefix="/ethernet", tags=["Ethernet"])


@router.post("/", response_model=ActionResponse)
def save_ethernet(form: EthernetForm, role: str = Depends(get_current_role)):
    return update_connection(form, role)
