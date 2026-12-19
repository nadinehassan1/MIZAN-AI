import json
import os

test_path = os.getenv("TEST_SET", "evaluation/test_set.json")
results_path = os.getenv("RESULTS", "evaluation/results_v2.json")

with open(test_path, encoding="utf-8") as f:
    labels = {q["question"]: q["expected_articles"] for q in json.load(f)}
with open(results_path, encoding="utf-8") as f:
    results = json.load(f)

hit_a = hit_b = n = 0
for q, r in results.items():
    exp = labels.get(q, [])
    if r["expected_route"] != "legal" or not exp:
        continue
    n += 1
    a = any(x in r["agentic_articles"] for x in exp)
    b = any(x in r.get("baseline_articles", []) for x in exp)
    hit_a += a
    hit_b += b
    if not (a and b):
        print(f"miss | expected {exp} | agentic {r['agentic_articles']} | baseline {r.get('baseline_articles')} | {q}")

print(f"\nlabeled legal questions: {n}")
print(f"baseline hit rate: {hit_b}/{n} = {hit_b / n:.0%}")
print(f"agentic hit rate:  {hit_a}/{n} = {hit_a / n:.0%}")