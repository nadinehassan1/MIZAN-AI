import io
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pypdf import PdfReader, PdfWriter

load_dotenv()
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

MODEL = "gemini-3.5-flash-lite"
PDF_PATH = "data/consumer_law_181_2018.pdf"
OUT_DIR = "data/consumer_raw"
PAGES = [13, 14, 15]          # page numbers as in the PDF (1-based)

PROMPT = """هذه صفحة مصورة من نص قانون مصري.
انسخ النص العربي كما هو حرفيا، كلمة بكلمة، بدون تلخيص أو تصحيح أو شرح أو ترجمة.
- اكتب أرقام المواد والأرقام داخل النص بالأرقام الإنجليزية (0-9).
- ابدأ كل مادة في سطر جديد بالشكل: مادة (رقم)
- تجاهل رأس الصفحة وتذييلها وأرقام الصفحات.
- إذا كانت كلمة غير مقروءة اكتب [غير مقروء] ولا تخمّن.
أخرج النص فقط."""

reader = PdfReader(PDF_PATH)

for page_no in PAGES:
    out_path = f"{OUT_DIR}/pages_{page_no:02d}_{page_no:02d}.txt"
    if os.path.exists(out_path):
        print("skip (already done):", out_path)
        continue

    writer = PdfWriter()
    writer.add_page(reader.pages[page_no - 1])
    buf = io.BytesIO()
    writer.write(buf)

    text = None
    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(data=buf.getvalue(), mime_type="application/pdf"),
                    PROMPT,
                ],
            )
            text = resp.text
            if not text:
                reason = resp.candidates[0].finish_reason if resp.candidates else "no candidates"
                print(f"page {page_no}: empty reply, reason = {reason} (try {attempt + 1})")
                time.sleep(10)
                continue
            break
        except Exception as e:
            print(f"page {page_no}: error (try {attempt + 1}):", str(e)[:200])
            time.sleep(20)

    if not text:
        print("FAILED:", out_path)
        continue

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("saved:", out_path, "-", len(text), "characters")
    time.sleep(5)

print("done")