import json
import re
from langgraph.types import interrupt
from graph.llm import get_llm, as_text
from graph import local_router
from graph.state import AgentState
from ingestion.store import get_vectorstore
from prompts.evaluate import EVALUATE_PROMPT, GIVE_UP_MESSAGE, REWRITE_PROMPT
from prompts.generate import CHITCHAT_PROMPT, GENERATE_PROMPT, OUT_OF_SCOPE_MESSAGE
from prompts.router import ROUTER_PROMPT

# label -> (route, which law to search)
LABELS = {
    "legal_labor": ("legal", "labor"),
    "legal_consumer": ("legal", "consumer"),
    "legal_both": ("legal", "all"),
    "chitchat": ("chitchat", "all"),
    "out_of_scope": ("out_of_scope", "all"),
}


def router_node(state: AgentState) -> dict:
    question = state["question"]

    if local_router.enabled():
        # PEFT: the LoRA-fine-tuned classifier, running locally
        label, confidence = local_router.classify(question)
        source = f"LoRA {confidence:.2f}"
    else:
        reply = as_text(get_llm().invoke(ROUTER_PROMPT.format(question=question)))
        reply = reply.strip().lower()
        # if the model's answer is unclear, the safe default is out_of_scope
        label = next((name for name in LABELS if name in reply), "out_of_scope")
        source = "Gemini"
    route, law_filter = LABELS[label]

    return {
        "route": route,
        "law_filter": law_filter,
        "trace": [f"Router ({source}): {label} -> route={route}, law={law_filter}"],
    }


def retrieve_node(state: AgentState) -> dict:
    query = state.get("search_query") or state["question"]
    law = state.get("law_filter", "all")

    kwargs = {"k": 6}
    if law in ("labor", "consumer"):
        kwargs["filter"] = {"law_key": law}

    docs = get_vectorstore().similarity_search(query, **kwargs)
    refs = ", ".join(f"{d.metadata['law_key']}:{d.metadata['article']}" for d in docs)
    return {
        "search_query": query,
        "documents": docs,
        "trace": [f"Retrieve: '{query}' -> {refs}"],
    }


def format_context(docs) -> str:
    blocks = []
    for d in docs:
        m = d.metadata
        body = "\n".join(d.page_content.split("\n")[1:])   # drop the law-name line
        blocks.append(f"[المصدر: {m['law']} - مادة {m['article']}]\n{body}")
    return "\n\n".join(blocks)


def generate_node(state: AgentState) -> dict:
    prompt = GENERATE_PROMPT.format(
        context=format_context(state["documents"]),
        question=state["question"],
    )
    answer = as_text(get_llm().invoke(prompt)).strip()
    return {"answer": answer, "trace": ["Generate: draft answer written"]}


def chitchat_node(state: AgentState) -> dict:
    reply = as_text(get_llm().invoke(CHITCHAT_PROMPT.format(question=state["question"])))
    return {
        "final_answer": reply.strip(),
        "trace": ["Chitchat: answered directly, no retrieval"],
    }


def out_of_scope_node(state: AgentState) -> dict:
    return {
        "final_answer": OUT_OF_SCOPE_MESSAGE,
        "trace": ["Out of scope: polite refusal"],
    }
def evaluate_node(state: AgentState) -> dict:
    prompt = EVALUATE_PROMPT.format(
        context=format_context(state["documents"]),
        question=state["question"],
        answer=state["answer"],
    )
    reply = as_text(get_llm().invoke(prompt))

    relevance, groundedness, reason = 0.5, 0.5, "تعذر قراءة تقييم النموذج"
    match = re.search(r"\{.*\}", reply, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            relevance = float(data.get("relevance", 0.5))
            groundedness = float(data.get("groundedness", 0.5))
            reason = str(data.get("reason", ""))
        except (ValueError, TypeError):
            pass

    score = min(relevance, groundedness)
    return {
        "eval_score": score,
        "eval_reason": reason,
        "trace": [
            f"Evaluate: relevance={relevance:.2f}, groundedness={groundedness:.2f} "
            f"-> score={score:.2f} | {reason}"
        ],
    }


def rewrite_node(state: AgentState) -> dict:
    old = state.get("search_query") or state["question"]
    prompt = REWRITE_PROMPT.format(
        question=state["question"],
        query=old,
        reason=state.get("eval_reason", ""),
    )
    new = as_text(get_llm().invoke(prompt)).strip().strip('"').strip("«»")
    retries = state.get("retry_count", 0) + 1
    return {
        "search_query": new,
        "retry_count": retries,
        "trace": [f"Rewrite (retry {retries}): '{old}' -> '{new}'"],
    }


def give_up_node(state: AgentState) -> dict:
    refs = "، ".join(
        f"مادة {d.metadata['article']}" for d in state.get("documents", [])
    ) or "لا يوجد"
    return {
        "final_answer": GIVE_UP_MESSAGE.format(articles=refs),
        "trace": ["Give up: retry limit reached, answer not reliable enough"],
    }
def human_review_node(state: AgentState) -> dict:
    sources = []
    for d in state.get("documents", []):
        m = d.metadata
        label = f"{m['law']} - مادة {m['article']}"
        if label not in sources:
            sources.append(label)

    # The graph PAUSES here. It resumes when the reviewer's decision arrives.
    decision = interrupt(
        {
            "question": state["question"],
            "answer": state["answer"],
            "sources": sources,
            "score": state.get("eval_score", 0.0),
        }
    )

    action = decision.get("decision", "approve")
    if action == "edit" and decision.get("edit", "").strip():
        final = decision["edit"].strip()
    elif action == "reject":
        final = "رفض المراجع هذه الإجابة ولم يتم إرسالها. يُرجى استشارة محامٍ مختص أو إعادة صياغة السؤال."
    else:
        action = "approve"
        final = state["answer"]

    return {
        "human_decision": action,
        "final_answer": final,
        "trace": [f"Human review: {action}"],
    }