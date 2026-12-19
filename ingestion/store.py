from pathlib import Path

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# absolute path, so the app finds the database whatever folder it is started from
DB_DIR = str(Path(__file__).resolve().parent.parent / "chroma_db")
COLLECTION = "egypt_law"
EMBEDDING_MODEL = "models/gemini-embedding-001"


def get_vectorstore():
    embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=embeddings,
        persist_directory=DB_DIR,
        collection_metadata={"hnsw:space": "cosine"},
    )