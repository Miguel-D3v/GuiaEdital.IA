"""REST endpoints for Google and local JWT authentication."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from modules.chat.auth.models import Usuario
from modules.chat.auth.schemas import AuthResponse, GoogleAuthRequest, UserResponse
from modules.chat.auth.security import get_current_user
from modules.chat.auth.service import authenticate_google


router = APIRouter(tags=["Chat Auth"])
DatabaseSession = Annotated[Session, Depends(get_db)]
AuthenticatedUser = Annotated[Usuario, Depends(get_current_user)]


@router.post("/auth/google", response_model=AuthResponse)
def google_auth(payload: GoogleAuthRequest, session: DatabaseSession) -> AuthResponse:
	"""Authenticate a Google ID token and return the local JWT."""
	access_token, usuario = authenticate_google(session, payload.id_token)
	return AuthResponse(
		access_token=access_token,
		token_type="bearer",
		user=UserResponse.model_validate(usuario),
	)


@router.get("/auth/me", response_model=UserResponse)
def read_authenticated_user(usuario: AuthenticatedUser) -> Usuario:
	"""Return the user resolved from the bearer JWT."""
	return usuario
