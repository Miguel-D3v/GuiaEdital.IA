"""Pydantic schemas for Google authentication."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class GoogleAuthRequest(BaseModel):
	"""Google Identity ID token supplied by the frontend."""

	id_token: str


class UserResponse(BaseModel):
	"""Public representation of an authenticated user."""

	model_config = ConfigDict(from_attributes=True)

	id: int
	google_sub: str
	email: str
	nome: str
	foto_url: str | None
	criado_em: datetime
	atualizado_em: datetime


class AuthResponse(BaseModel):
	"""JWT and authenticated user returned after Google login."""

	access_token: str
	token_type: str = "bearer"
	user: UserResponse
