import time
from graph.nodes import router_node

tests = [
    ("تم فصلي من العمل بدون سبب", "legal"),
    ("كم مدة الإجازة السنوية؟", "legal"),
    ("اشتريت موبايل بيهنج وعايز أرجعه", "legal"),
    ("اشتريت منتج بعد إعلان مضلل وصاحب العمل رفض يدفع لي", "legal"),
    ("مرحبا", "chitchat"),
    ("شكرا ليك", "chitchat"),
    ("إنت مين؟", "chitchat"),
    ("هل أرفع قضية على صاحب العمل؟", "out_of_scope"),
    ("اكتب لي صحيفة دعوى", "out_of_scope"),
    ("عايز أطرد المستأجر من شقتي", "out_of_scope"),
    ("إزاي أعمل كشري؟", "out_of_scope"),
]

ok = 0
for q, expected in tests:
    out = router_node({"question": q})
    good = out["route"] == expected
    ok += good
    print("OK " if good else "BAD", q, "->", out["trace"][0])
    time.sleep(2)

print(f"\n{ok} / {len(tests)} correct")