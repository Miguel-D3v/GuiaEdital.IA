"""Google ID token validation, JWT handling and authentication dependency."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.transport import requests
from google.oauth2 import id_token
from sqlalchemy.orm import Session

from core.config import (
	GOOGLE_CLIENT_ID,
	JWT_ALGORITHM,
	JWT_EXPIRE_HOURS,
	JWT_SECRET_KEY,
)
from core.database import get_db
from modules.chat.auth.models import Usuario
from modules.chat.auth.repository import get_user_by_id


bearer_scheme = HTTPBearer(auto_error=False)


def verify_google_id_token(raw_token: str) -> dict:
	"""Verify a Google ID token and return its claims."""
	if not GOOGLE_CLIENT_ID:
		raise ValueError("GOOGLE_CLIENT_ID não foi configurado.")
	return id_token.verify_oauth2_token(
		raw_token,
		requests.Request(),
		audience=GOOGLE_CLIENT_ID,
	)


def create_access_token(user_id: int) -> str:
	"""Create a signed JWT containing the local user ID."""
	if not JWT_SECRET_KEY:
		raise ValueError("JWT_SECRET_KEY não foi configurado.")
	now = datetime.now(timezone.utc)
	payload = {
		"sub": str(user_id),
		"iat": now,
		"exp": now + timedelta(hours=JWT_EXPIRE_HOURS),
	}
	return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(raw_token: str) -> dict:
	"""Decode and validate a local JWT."""
	if not JWT_SECRET_KEY:
		raise ValueError("JWT_SECRET_KEY não foi configurado.")
	return jwt.decode(raw_token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])


def get_current_user(
	credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
	session: Session = Depends(get_db),
) -> Usuario:
	"""Resolve the bearer JWT to an existing database user."""
	unauthorized = HTTPException(
		status_code=status.HTTP_401_UNAUTHORIZED,
		detail="Não autorizado.",
		headers={"WWW-Authenticate": "Bearer"},
	)
	if credentials is None:
		raise unauthorized

	try:
		payload = decode_access_token(credentials.credentials)
		user_id = int(payload["sub"])
	except (jwt.PyJWTError, KeyError, TypeError, ValueError):
		raise unauthorized

	usuario = get_user_by_id(session, user_id)
	if usuario is None:
		raise unauthorized
	return usuario
