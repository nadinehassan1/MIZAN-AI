
import json
from pathlib import Path

from langchain_core.documents import Document

from ingestion.store import get_vectorstore

BASE_DIR = Path(__file__).resolve().parent.parent

SOURCES = [
    ("labor", BASE_DIR / "data" / "labor_law_articles.json"),
    ("consumer", BASE_DIR / "data" / "consumer_law_articles.json"),
]

MAX_CHARS = 2500


def split_text(text):
    if len(text) <= MAX_CHARS:
        return [text]

    parts = []
    current = ""

    for line in text.split("\n"):
        if current and len(current) + len(line) + 1 > MAX_CHARS:
            parts.append(current.strip())
            current = ""

        current += line + "\n"

    if current.strip():
        parts.append(current.strip())

    return parts


def initialize_database():
    vectorstore = get_vectorstore()

    if vectorstore._collection.count() > 0:
        return

    documents = []
    ids = []
    seen = set()

    for key, path in SOURCES:
        with open(path, encoding="utf-8") as file:
            articles = json.load(file)

        for article in articles:
            for index, part in enumerate(split_text(article["text"])):
                body = (
                    part
                    if index == 0
                    else f"مادة ({article['article']}) - تتمة\n{part}"
                )

                doc_id = (
                    f"{key}-{article['article']}-"
                    f"{article['suffix']}-{index + 1}"
                )

                if doc_id in seen:
                    doc_id += "-dup"

                seen.add(doc_id)

                documents.append(
                    Document(
                        page_content=f"{article['law']}\n{body}",
                        metadata={
                            "law": article["law"],
                            "law_key": key,
                            "article": article["article"],
                            "suffix": article["suffix"],
                            "section": article.get("section", ""),
                            "part": index + 1,
                            "page": article.get("page", 0),
                        },
                    )
                )
                ids.append(doc_id)

    for start in range(0, len(documents), 20):
        vectorstore.add_documents(
            documents=documents[start:start + 20],
            ids=ids[start:start + 20],
        )

    print(f"MIZAN AI database initialized: {len(documents)} documents")
