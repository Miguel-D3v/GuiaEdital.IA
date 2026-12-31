"""FastAPI application entry point."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from core.database import check_database
from modules.ranking.router import router as ranking_router
from modules.chat.auth.router import router as chat_auth_router
from modules.chat.assistant.router import router as chat_assistant_router


app = FastAPI(
	title="CEDERJ Ranking API",
	version="1.0.0",
	description="API REST para consulta de candidatos e rankings do vestibular.",
)

app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=False,
	allow_methods=["*"],
	allow_headers=["*"],
)


@app.get("/api/v1/health", tags=["Health"], status_code=status.HTTP_200_OK)
def health_check() -> dict[str, str]:
	"""Check API and PostgreSQL availability."""
	try:
		check_database()
	except Exception as error:
		raise HTTPException(
			status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
			detail="Database unavailable",
		) from error
	return {"status": "ok", "database": "connected"}


app.include_router(ranking_router, prefix="/api/v1")
app.include_router(chat_auth_router, prefix="/api/v1")
app.include_router(chat_assistant_router, prefix="/api/v1")
