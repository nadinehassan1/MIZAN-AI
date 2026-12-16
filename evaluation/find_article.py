import json
import sys

query = sys.argv[1]
for key, path in (
    ("labor", "data/labor_law_articles.json"),
    ("consumer", "data/consumer_law_articles.json"),
):
    with open(path, encoding="utf-8") as f:
        for a in json.load(f):
            if query in a["text"]:
                snippet = a["text"][:110].replace("\n", " ")
                print(f"{key} مادة {a['article']}: {snippet}")