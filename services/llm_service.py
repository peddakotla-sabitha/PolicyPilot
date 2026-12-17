from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client()  # reads GEMINI_API_KEY from the environment
MODEL_NAME = "gemini-3.5-flash-lite"


async def generate_reply(
    history: list[dict], question: str, memories: list[str]
) -> str:
    contents = history + [{"role": "user", "parts": [{"text": question}]}]
    config = None
    if memories:
        facts = "\n".join(f"- {fact}" for fact in memories)
        config = types.GenerateContentConfig(
            system_instruction=(
                f"Known facts about the user:\n{facts}\n\n"
                "Use these facts naturally and do not mention that they came from "
                "memory unless asked."
            )
        )

    response = await client.aio.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=config,
    )
    return response.text