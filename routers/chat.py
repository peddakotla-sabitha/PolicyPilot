from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models.users import User
from schemas.question import AskRequest
from services import chat_service

router = APIRouter(tags=["chat"])


@router.post("/ask")
async def ask(
    body: AskRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await chat_service.handle_question(
        db, body.text, body.conversation_id, current_user, background_tasks
    )