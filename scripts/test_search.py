from dotenv import load_dotenv
from ingestion.store import get_vectorstore

load_dotenv()
vs = get_vectorstore()

queries = [
    "تم فصلي من العمل بدون سبب",
    "اشتريت منتج معيب وعايز أرجعه",
    "كم مدة الإجازة السنوية؟",
]

for q in queries:
    print("\n==", q)
    for doc, score in vs.similarity_search_with_score(q, k=3):
        m = doc.metadata
        body = " ".join(doc.page_content.split("\n")[1:])[:230]
        print(f"  [{m['law_key']} مادة {m['article']}] {score:.3f}")
        print("   ", body)