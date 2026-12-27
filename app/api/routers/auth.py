import secrets

from fastapi import APIRouter, Depends, Form, HTTPException, Request

from app.api.dependencies import get_current_role
from app.config import PASSWORDS, ROLES
from app.models.response import UserResponse

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/login", response_model=UserResponse)
def login(request: Request, login: str = Form(...), password: str = Form(...)):
    request.session.clear()
    if login not in ROLES or not secrets.compare_digest(
        password.encode(), PASSWORDS[login].encode()
    ):
        raise HTTPException(401, "Проверьте логин и пароль")
    request.session["role"] = login
    return {"role": login, "name": ROLES[login]}


@router.get("/me", response_model=UserResponse)
def get_user(role: str = Depends(get_current_role)):
    return {"role": role, "name": ROLES[role]}


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}
