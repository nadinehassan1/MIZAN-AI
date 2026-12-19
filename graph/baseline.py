"""Single-pass RAG baseline: what a "normal" RAG chatbot does.

Same retriever and the same generation prompt as MIZAN, but no router, no law filter,
no evaluator, no retry loop and no human review. Used by the evaluation and by the UI's
side-by-side comparison.
"""
import time

from graph.llm import as_text, get_llm
from graph.nodes import format_context
from ingestion.store import get_vectorstore
from prompts.generate import GENERATE_PROMPT


def run_baseline(question, k=6):
    """Return (documents, answer, seconds) for one question."""
    t0 = time.time()
    docs = get_vectorstore().similarity_search(question, k=k)
    prompt = GENERATE_PROMPT.format(context=format_context(docs), question=question)
    answer = as_text(get_llm().invoke(prompt)).strip()
    return docs, answer, time.time() - t0
