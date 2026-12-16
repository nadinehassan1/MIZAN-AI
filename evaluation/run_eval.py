import json
import os
import re
import statistics
import time
import uuid

from dotenv import load_dotenv

load_dotenv()
os.environ.pop("EVAL_THRESHOLD", None)   # the evaluation must use the normal 0.7 threshold

from langgraph.types import Command

from graph.build import build_graph
from graph.edges import THRESHOLD
from graph.llm import as_text, get_llm
from graph.nodes import format_context
from ingestion.store import get_vectorstore
from prompts.generate import GENERATE_PROMPT

TEST_SET = os.getenv("TEST_SET", "evaluation/test_set.json")
RESULTS = os.getenv("RESULTS", "evaluation/results.json")
JUDGE_RUNS = 2
PAUSE = 3          # seconds between model calls (free-tier rate limit)

JUDGE_PROMPT = """أنت مدقق حقائق صارم. لديك إجابة من مساعد قانوني ونصوص المواد القانونية التي اعتمد عليها.
قسّم الإجابة إلى ادعاءات واقعية منفصلة (تجاهل الجملة الختامية التي تقول إنها معلومات عامة وليست استشارة).
لكل ادعاء قرر هل هو مدعوم صراحة بنص المواد المذكورة أدناه (true) أو غير مدعوم (false).

المواد:
{context}

الإجابة:
{answer}

أجب بصيغة JSON فقط وبدون أي نص آخر:
{{"claims": [{{"claim": "نص الادعاء", "supported": true}}]}}"""

llm = get_llm()
vs = get_vectorstore()
app = build_graph()


def pause():
    time.sleep(PAUSE)


def with_retry(fn):
    for attempt in range(3):
        try:
            return fn()
        except Exception as e:
            print("   error:", str(e)[:150], "- waiting")
            time.sleep(20 * (attempt + 1))
    raise RuntimeError("failed after 3 tries")


def run_agentic(question):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    t0 = time.time()
    app.invoke({"question": question, "retry_count": 0, "trace": []}, config)
    paused = bool(app.get_state(config).next)
    if paused:   # auto-approve the human review so the run can finish
        app.invoke(Command(resume={"decision": "approve", "edit": ""}), config)
    latency = time.time() - t0
    return app.get_state(config).values, latency, paused


def run_baseline(question):
    t0 = time.time()
    docs = vs.similarity_search(question, k=6)     # no router, no filter, no evaluator
    prompt = GENERATE_PROMPT.format(context=format_context(docs), question=question)
    answer = as_text(llm.invoke(prompt)).strip()
    return docs, answer, time.time() - t0


def judge(answer, docs):
    scores = []
    for _ in range(JUDGE_RUNS):
        prompt = JUDGE_PROMPT.format(context=format_context(docs), answer=answer)
        reply = with_retry(lambda: as_text(llm.invoke(prompt)))
        pause()
        score = None
        m = re.search(r"\{.*\}", reply, re.DOTALL)
        if m:
            try:
                claims = json.loads(m.group())["claims"]
                if claims:
                    score = sum(1 for c in claims if c.get("supported") is True) / len(claims)
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
        scores.append(score)
    return scores


def citation_validity(answer, docs):
    cited = {int(n) for n in re.findall(r"مادة\s*\(?(\d+)", answer)}
    got = {d.metadata["article"] for d in docs}
    return len(cited & got) / len(cited) if cited else None


def articles_of(docs):
    return sorted({d.metadata["article"] for d in docs})


# ---------------------------------------------------------------- run
with open(TEST_SET, encoding="utf-8") as f:
    test_set = json.load(f)
results = {}
if os.path.exists(RESULTS):
    with open(RESULTS, encoding="utf-8") as f:
        results = json.load(f)

print(f"threshold = {THRESHOLD} | {len(test_set)} questions | {len(results)} already done\n")

for i, item in enumerate(test_set, 1):
    q = item["question"]
    if q in results:
        continue
    print(f"[{i}/{len(test_set)}] {q}")

    state, latency, paused = with_retry(lambda: run_agentic(q))
    docs = state.get("documents", [])
    gave_up = any(t.startswith("Give up") for t in state.get("trace", []))
    rec = {
        "expected_route": item["route"],
        "expected_law": item["law"],
        "expected_articles": item["expected_articles"],
        "route": state.get("route"),
        "law_filter": state.get("law_filter"),
        "latency": latency,
        "retries": state.get("retry_count", 0),
        "gave_up": gave_up,
        "agentic_articles": articles_of(docs),
        "agentic_answer": state.get("final_answer", ""),
    }
    pause()

    if state.get("route") == "legal" and not gave_up and item["route"] == "legal":
        rec["agentic_faith"] = judge(state["answer"], docs)
        rec["agentic_cite"] = citation_validity(state["answer"], docs)

    if item["route"] in ("legal", "out_of_scope"):
        bdocs, banswer, blat = with_retry(lambda: run_baseline(q))
        rec["baseline_latency"] = blat
        rec["baseline_articles"] = articles_of(bdocs)
        rec["baseline_answer"] = banswer
        pause()
        if item["route"] == "legal":
            rec["baseline_faith"] = judge(banswer, bdocs)
            rec["baseline_cite"] = citation_validity(banswer, bdocs)

    results[q] = rec
    with open(RESULTS, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- summary
def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.mean(xs) if xs else float("nan")


def faith_mean(recs, key):
    per_question = [mean(r.get(key, [])) for r in recs if r.get(key)]
    return mean(per_question), len(per_question)


recs = list(results.values())
legal = [r for r in recs if r["expected_route"] == "legal"]

print("\n" + "=" * 60)
print("RESULTS")
print("=" * 60)

ok = sum(r["route"] == r["expected_route"] for r in recs)
print(f"\nRouting accuracy: {ok}/{len(recs)} = {ok / len(recs):.0%}")
for route in ("legal", "chitchat", "out_of_scope"):
    sub = [r for r in recs if r["expected_route"] == route]
    good = sum(r["route"] == route for r in sub)
    print(f"   {route}: {good}/{len(sub)}")
law_ok = sum(r["law_filter"] == r["expected_law"] for r in legal)
print(f"Law chosen exactly (legal questions): {law_ok}/{len(legal)}")

labeled = [r for r in legal if r["expected_articles"]]
hit_a = sum(any(a in r["agentic_articles"] for a in r["expected_articles"]) for r in labeled)
hit_b = sum(any(a in r.get("baseline_articles", []) for a in r["expected_articles"]) for r in labeled)
print(f"\nRetrieval hit rate over {len(labeled)} labeled questions:")
print(f"   single-pass baseline: {hit_b}/{len(labeled)} = {hit_b / len(labeled):.0%}")
print(f"   agentic:              {hit_a}/{len(labeled)} = {hit_a / len(labeled):.0%}")

fa, na = faith_mean(legal, "agentic_faith")
fb, nb = faith_mean(legal, "baseline_faith")
print("\nFaithfulness (share of claims supported by retrieved articles):")
print(f"   single-pass baseline: {fb:.2f} over {nb} answers")
print(f"   agentic:              {fa:.2f} over {na} answers")
print(f"   agentic gave up on {sum(r['gave_up'] for r in legal)} of {len(legal)} legal questions")

diffs = []
for r in legal:
    for key in ("agentic_faith", "baseline_faith"):
        s = r.get(key)
        if s and len(s) == 2 and None not in s:
            diffs.append(abs(s[0] - s[1]))
print(f"Judge inconsistency (mean difference between 2 runs on the same answer): {mean(diffs):.2f}")

print("\nCitation validity (cited article numbers that were really retrieved):")
print(f"   single-pass baseline: {mean([r.get('baseline_cite') for r in legal]):.2f}")
print(f"   agentic:              {mean([r.get('agentic_cite') for r in legal]):.2f}")

print("\nAverage latency, agentic graph, by route taken:")
for route in ("legal", "chitchat", "out_of_scope"):
    sub = [r["latency"] for r in recs if r["route"] == route]
    if sub:
        print(f"   {route}: {mean(sub):.1f} s over {len(sub)} questions")
print(f"   single-pass baseline: {mean([r.get('baseline_latency') for r in recs]):.1f} s")

print(f"\nLegal questions that needed a retry: {sum(r['retries'] > 0 for r in legal)}/{len(legal)}")

print("\nOut-of-scope questions that the baseline answered anyway:")
for q, r in results.items():
    if r["expected_route"] == "out_of_scope" and r.get("baseline_answer"):
        print("  -", q, "->", r["baseline_answer"][:90].replace("\n", " "))