import operator
from typing import Annotated, List, TypedDict

from langchain_core.documents import Document


class AgentState(TypedDict, total=False):
    # input
    question: str

    # routing
    route: str                 # "legal" | "chitchat" | "out_of_scope"
    law_filter: str            # "labor" | "consumer" | "all"

    # retrieval
    search_query: str          # the query actually sent to the vector store
    documents: List[Document]

    # generation
    answer: str

    # self-correction loop
    eval_score: float          # 0 to 1
    eval_reason: str
    retry_count: int

    # human in the loop
    human_decision: str        # "approve" | "edit" | "reject"
    human_edit: str

    # final result shown to the user
    final_answer: str

    # a log of what happened, for the UI (each node appends one line)
    trace: Annotated[list, operator.add]