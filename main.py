import logging
logging.basicConfig(level=logging.INFO)
from fastapi import FastAPI

import models.conversations
import models.messages
import models.user_memory
import models.users
from routers import auth, chat, memory

app = FastAPI()
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(memory.router)