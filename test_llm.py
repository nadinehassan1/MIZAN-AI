from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")


def as_text(message):
    """Return the answer as a plain string, whatever format the model uses."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "") for block in content if isinstance(block, dict)
    )


reply = llm.invoke("ما هي حقوق العامل عند الفصل التعسفي في مصر؟ أجب في جملتين.")
print(as_text(reply))