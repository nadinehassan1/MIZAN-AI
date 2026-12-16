from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from graph.edges import route_after_eval, route_after_router
from graph.nodes import (
    chitchat_node, evaluate_node, generate_node, give_up_node,
    human_review_node, out_of_scope_node, retrieve_node, rewrite_node, router_node,
)
from graph.state import AgentState


def build_graph():
    g = StateGraph(AgentState)

    g.add_node("router", router_node)
    g.add_node("retrieve", retrieve_node)
    g.add_node("generate", generate_node)
    g.add_node("evaluate", evaluate_node)
    g.add_node("rewrite", rewrite_node)
    g.add_node("human_review", human_review_node)
    g.add_node("give_up", give_up_node)
    g.add_node("chitchat", chitchat_node)
    g.add_node("out_of_scope", out_of_scope_node)

    g.add_edge(START, "router")
    g.add_conditional_edges(
        "router",
        route_after_router,
        {"legal": "retrieve", "chitchat": "chitchat", "out_of_scope": "out_of_scope"},
    )
    g.add_edge("retrieve", "generate")
    g.add_edge("generate", "evaluate")
    g.add_conditional_edges(
        "evaluate",
        route_after_eval,
        # a good answer goes to the human reviewer before it is delivered
        {"finalize": "human_review", "rewrite": "rewrite", "give_up": "give_up"},
    )
    g.add_edge("rewrite", "retrieve")          # the self-correction loop

    for last in ("human_review", "give_up", "chitchat", "out_of_scope"):
        g.add_edge(last, END)

    # the checkpointer is what lets the graph pause and resume
    return g.compile(checkpointer=MemorySaver())