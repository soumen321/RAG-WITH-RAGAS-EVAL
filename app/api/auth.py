from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from app.services.rbac_service import RBACService

security = HTTPBasic()
router = APIRouter(prefix="/auth", tags=["auth"])
rbac_service = RBACService()


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str
    role: str


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    if not rbac_service.authenticate_user(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    role = rbac_service.get_user_role(payload.username) or "employee"
    token = rbac_service.issue_session(payload.username)
    return LoginResponse(token=token, username=payload.username, role=role)


@router.get("/me")
def me(token: str):
    session = rbac_service.validate_session(token)
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    return session


@router.get("/users")
def get_users():
    return {"users": rbac_service.list_users()}


@router.get("/history")
def get_history(token: str):
    session = rbac_service.validate_session(token)
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    return {"history": rbac_service.get_chat_history(session["username"], limit=12)}
