from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

MODEL = "gemini-3.5-flash-lite"


def get_llm():
    return ChatGoogleGenerativeAI(model=MODEL)


def as_text(message):
    """Return the model's answer as a plain string, whatever format it uses."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "") for block in content if isinstance(block, dict)
    )