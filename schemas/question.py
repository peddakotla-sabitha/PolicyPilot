from pydantic import BaseModel

class AskRequest(BaseModel):
    text: str
    conversation_id: str | None = None