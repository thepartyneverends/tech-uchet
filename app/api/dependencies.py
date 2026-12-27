from fastapi import HTTPException, Request

from app.config import ROLES


def get_current_role(request: Request):
    """Проверка сессии для всех маршрутов с данными."""
    role = request.session.get("role")
    if role not in ROLES:
        raise HTTPException(401, "Войдите в систему")
    return role
