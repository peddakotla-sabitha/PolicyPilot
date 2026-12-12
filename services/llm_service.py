from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client()  # reads GEMINI_API_KEY from the environment
MODEL_NAME = "gemini-3.5-flash-lite"


async def generate_reply(history: list[dict], question: str) -> str:
    contents = history + [{"role": "user", "parts": [{"text": question}]}]
    response = await client.aio.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
    )
    return response.text