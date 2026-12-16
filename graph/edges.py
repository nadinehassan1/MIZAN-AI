from graph.state import AgentState

THRESHOLD = 0.7     # minimum quality score to accept an answer
MAX_RETRIES = 2     # how many times we may rewrite the query and search again


def route_after_router(state: AgentState) -> str:
    """Conditional edge 1: which path does this question take?"""
    return state["route"]          # "legal" | "chitchat" | "out_of_scope"


def route_after_eval(state: AgentState) -> str:
    """Conditional edge 2: accept, retry, or give up?"""
    if state["eval_score"] >= THRESHOLD:
        return "finalize"
    if state.get("retry_count", 0) >= MAX_RETRIES:
        return "give_up"
    return "rewrite"