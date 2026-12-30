"""SQLAlchemy persistence operations for chat users."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from modules.chat.auth.models import Usuario


def get_user_by_google_sub(session: Session, google_sub: str) -> Usuario | None:
	"""Find a user using the stable Google subject identifier."""
	return session.scalar(select(Usuario).where(Usuario.google_sub == google_sub))


def get_user_by_id(session: Session, user_id: int) -> Usuario | None:
	"""Find a user by its local primary key."""
	return session.get(Usuario, user_id)


def upsert_google_user(
	session: Session,
	google_sub: str,
	email: str,
	nome: str,
	foto_url: str | None,
) -> Usuario:
	"""Create or update a local user from verified Google claims."""
	usuario = get_user_by_google_sub(session, google_sub)
	if usuario is None:
		usuario = Usuario(
			google_sub=google_sub,
			email=email,
			nome=nome,
			foto_url=foto_url,
		)
		session.add(usuario)
	else:
		usuario.email = email
		usuario.nome = nome
		usuario.foto_url = foto_url

	session.commit()
	session.refresh(usuario)
	return usuario
