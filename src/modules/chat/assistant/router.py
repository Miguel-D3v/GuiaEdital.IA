"""REST endpoint for the authenticated RAG assistant."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from modules.chat.assistant.schemas import ChatRequest, ChatResponse
from modules.chat.assistant.service import answer_question
from modules.chat.auth.models import Usuario
from modules.chat.auth.security import get_current_user


router = APIRouter(tags=["Chat Assistant"])
DatabaseSession = Annotated[Session, Depends(get_db)]
AuthenticatedUser = Annotated[Usuario, Depends(get_current_user)]


@router.post("/chat", response_model=ChatResponse)
def chat(
	payload: ChatRequest,
	session: DatabaseSession,
	_current_user: AuthenticatedUser,
) -> ChatResponse:
	"""Answer a question using retrieved edital and system evidence."""
	return answer_question(session, payload.pergunta)
