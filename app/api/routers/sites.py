from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role
from app.core import equipment_processor
from app.core.equipment import edit_equipment
from app.models.equipment import EditForm
from app.models.response import ActionResponse

router = APIRouter(prefix="/sites", tags=["Объекты"])


@router.get("/")
def get_plan(role: str = Depends(get_current_role)):
    return equipment_processor.get_plan()


@router.get("/{site_id}")
def get_site(site_id: int, role: str = Depends(get_current_role)):
    return equipment_processor.get_site(site_id=site_id)


@router.post("/edit", response_model=ActionResponse)
def save_sites(form: EditForm, role: str = Depends(get_current_role)):
    return edit_equipment(form, role)
