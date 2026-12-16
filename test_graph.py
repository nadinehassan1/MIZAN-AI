from graph.build import build_graph

app = build_graph()

# diagram code for the report (paste it into mermaid.live to see the picture)
print(app.get_graph().draw_mermaid())

questions = [
    "كم مدة الإجازة السنوية؟",
    "اشتريت موبايل بيهنج وعايز أرجعه",
    "المدير بتاعي بيزعق فيا طول الوقت",
    "مرحبا",
    "هل أرفع قضية؟",
]

for q in questions:
    result = app.invoke({"question": q, "retry_count": 0, "trace": []})
    print("\n==========", q)
    for line in result["trace"]:
        print("  ", line)
    print("FINAL:", result["final_answer"][:350])