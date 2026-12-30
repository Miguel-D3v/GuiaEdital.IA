"""SQLAlchemy engine, declarative base, and database dependencies."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.config import DATABASE_URL


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
	"""Base class for SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
	"""Yield a database session and always close it after the request."""
	database = SessionLocal()
	try:
		yield database
	finally:
		database.close()


def check_database() -> bool:
	"""Run a lightweight query to verify database connectivity."""
	with engine.connect() as connection:
		connection.execute(text("SELECT 1"))
	return True
