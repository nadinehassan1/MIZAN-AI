import json
import os
from dotenv import load_dotenv

from ingestion.store import get_vectorstore

load_dotenv()


PATH = os.getenv("TEST_SET", "evaluation/test_set.json")

with open(PATH, encoding="utf-8") as f:
    data = json.load(f)

vs = get_vectorstore()

todo = [q for q in data if q["route"] == "legal" and not q["expected_articles"]]
print(f"{len(todo)} legal questions still need a label.\n")

for item in todo:
    print("=" * 70)
    print("QUESTION:", item["question"], "| law:", item["law"])

    kwargs = {"k": 8}
    if item["law"] in ("labor", "consumer"):
        kwargs["filter"] = {"law_key": item["law"]}

    shown = []
    for d in vs.similarity_search(item["question"], **kwargs):
        n = d.metadata["article"]
        if n in shown:
            continue
        shown.append(n)
        body = " ".join(d.page_content.split("\n")[1:])[:260]
        print(f"\n  [{n}] {body}")

    ans = input(
        "\nWhich article number(s) really answer this question?\n"
        "(type e.g. 33   or   33,34   |  Enter = skip  |  q = quit): "
    ).strip()

    if ans.lower() == "q":
        break
    if ans:
        nums = [int(x) for x in ans.replace("،", ",").split(",") if x.strip().isdigit()]
        if nums:
            item["expected_articles"] = nums
            with open(PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            print("saved:", nums)

print("\nfinished.")