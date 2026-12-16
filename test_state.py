from graph.llm import get_llm, as_text
from graph.state import AgentState

state: AgentState = {"question": "مرحبا", "retry_count": 0, "trace": []}
print(state)
print(as_text(get_llm().invoke("قل مرحبا بكلمة واحدة")))