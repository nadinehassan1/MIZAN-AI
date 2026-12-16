from pypdf import PdfReader

reader = PdfReader("data/consumer_law_181_2018.pdf")
for i, page in enumerate(reader.pages):
    n = len(page.extract_text() or "")
    print(f"page {i}: {n} characters")