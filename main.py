from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.question import AskRequest
from services import chat_service

app = FastAPI()

@app.post("/ask")
async def ask(body: AskRequest, db: AsyncSession = Depends(get_db)):
    return await chat_service.handle_question(db, body.text, body.conversation_id)