from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role
from app.core import signals
from app.core.channels import update_channel
from app.models.equipment import SignalForm
from app.models.response import ActionResponse

router = APIRouter(prefix="/signals", tags=["Сигналы"])


@router.get("/values")
def get_values(role: str = Depends(get_current_role)):
    return signals.get_values()


@router.post("/", response_model=ActionResponse)
def save_signals(form: SignalForm, role: str = Depends(get_current_role)):
    return update_channel(form, role)
