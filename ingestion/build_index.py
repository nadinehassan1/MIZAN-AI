import json
import time

from dotenv import load_dotenv
from langchain_core.documents import Document

from ingestion.store import get_vectorstore

load_dotenv()

SOURCES = [
    ("labor", "data/labor_law_articles.json"),
    ("consumer", "data/consumer_law_articles.json"),
]
MAX_CHARS = 2500   # long articles are split into parts
BATCH = 20
PAUSE = 15         # seconds between batches (free-tier rate limit)


def split_text(text):
    if len(text) <= MAX_CHARS:
        return [text]
    parts, cur = [], ""
    for line in text.split("\n"):
        if cur and len(cur) + len(line) + 1 > MAX_CHARS:
            parts.append(cur.strip())
            cur = ""
        cur += line + "\n"
    if cur.strip():
        parts.append(cur.strip())
    return parts


docs, ids, seen = [], [], set()
for key, path in SOURCES:
    with open(path, encoding="utf-8") as f:
        articles = json.load(f)
    for a in articles:
        for j, part in enumerate(split_text(a["text"])):
            body = part if j == 0 else f"مادة ({a['article']}) - تتمة\n{part}"
            doc_id = f"{key}-{a['article']}-{a['suffix']}-{j + 1}"
            if doc_id in seen:
                doc_id += "-dup"
            seen.add(doc_id)
            ids.append(doc_id)
            docs.append(
                Document(
                    page_content=f"{a['law']}\n{body}",
                    metadata={
                        "law": a["law"],
                        "law_key": key,
                        "article": a["article"],
                        "suffix": a["suffix"],
                        "section": a.get("section", ""),
                        "part": j + 1,
                        "page": a.get("page", 0),
                    },
                )
            )

print("pieces to index:", len(docs))

vs = get_vectorstore()
existing = set(vs.get()["ids"])
todo = [(d, i) for d, i in zip(docs, ids) if i not in existing]
print("already indexed:", len(existing), "| remaining:", len(todo))

for start in range(0, len(todo), BATCH):
    chunk = todo[start:start + BATCH]
    for attempt in range(4):
        try:
            vs.add_documents(
                documents=[d for d, _ in chunk],
                ids=[i for _, i in chunk],
            )
            print(f"indexed {start + len(chunk)} / {len(todo)}")
            break
        except Exception as e:
            print("error:", str(e)[:200], "- waiting")
            time.sleep(30 * (attempt + 1))
    else:
        print("giving up on this batch - run the script again later")
        break
    time.sleep(PAUSE)

print("done. total in database:", len(vs.get()["ids"]))