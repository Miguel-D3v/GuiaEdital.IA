"""Authentication orchestration for Google login."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from modules.chat.auth.models import Usuario
from modules.chat.auth.repository import upsert_google_user
from modules.chat.auth.security import create_access_token, verify_google_id_token


UNAUTHORIZED = HTTPException(
	status_code=status.HTTP_401_UNAUTHORIZED,
	detail="Token Google inválido ou expirado.",
	headers={"WWW-Authenticate": "Bearer"},
)


def authenticate_google(session: Session, id_token: str) -> tuple[str, Usuario]:
	"""Verify Google claims, upsert the user and create a local JWT."""
	try:
		claims = verify_google_id_token(id_token)
	except Exception as error:
		raise UNAUTHORIZED from error

	google_sub = claims.get("sub")
	email = claims.get("email")
	nome = claims.get("name")
	foto_url = claims.get("picture")
	if not google_sub or not email or not nome:
		raise UNAUTHORIZED

	usuario = upsert_google_user(
		session=session,
		google_sub=str(google_sub),
		email=str(email),
		nome=str(nome),
		foto_url=str(foto_url) if foto_url else None,
	)
	access_token = create_access_token(usuario.id)
	return access_token, usuario
