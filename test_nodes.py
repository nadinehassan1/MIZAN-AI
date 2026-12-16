from graph.nodes import (
    router_node, retrieve_node, generate_node, chitchat_node, out_of_scope_node,
)


def run(question):
    state = {"question": question, "trace": []}
    state.update(router_node(state))
    if state["route"] == "legal":
        state.update(retrieve_node(state))
        state.update(generate_node(state))
        state["final_answer"] = state["answer"]
    elif state["route"] == "chitchat":
        state.update(chitchat_node(state))
    else:
        state.update(out_of_scope_node(state))

    print("\n==", question)
    print("trace:", state["trace"])
    print(state["final_answer"])


for q in ["كم مدة الإجازة السنوية؟", "اشتريت موبايل بيهنج وعايز أرجعه", "مرحبا", "هل أرفع قضية؟"]:
    run(q)