import io
import os
import sys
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
PAGES_PER_CHUNK = 3

PROMPT = """هذه صفحات مصورة من نص قانون مصري.
انسخ النص العربي كما هو حرفيا، كلمة بكلمة، بدون تلخيص أو تصحيح أو شرح أو ترجمة.
- اكتب أرقام المواد والأرقام داخل النص بالأرقام الإنجليزية (0-9).
- ابدأ كل مادة في سطر جديد بالشكل: مادة (رقم)
- تجاهل رأس الصفحة وتذييلها وأرقام الصفحات.
- إذا كانت كلمة غير مقروءة اكتب [غير مقروء] ولا تخمّن.
أخرج النص فقط."""

os.makedirs(OUT_DIR, exist_ok=True)
reader = PdfReader(PDF_PATH)
total = len(reader.pages)
chunks = [(s, min(s + PAGES_PER_CHUNK, total)) for s in range(0, total, PAGES_PER_CHUNK)]
max_chunks = int(sys.argv[1]) if len(sys.argv) > 1 else len(chunks)

for start, end in chunks[:max_chunks]:
    out_path = f"{OUT_DIR}/pages_{start + 1:02d}_{end:02d}.txt"
    if os.path.exists(out_path):
        print("skip (already done):", out_path)
        continue

    writer = PdfWriter()
    for p in range(start, end):
        writer.add_page(reader.pages[p])
    buf = io.BytesIO()
    writer.write(buf)

    text = None
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(data=buf.getvalue(), mime_type="application/pdf"),
                    PROMPT,
                ],
            )
            text = resp.text
            break
        except Exception as e:
            print(f"error on pages {start + 1}-{end} (try {attempt + 1}):", str(e)[:200])
            time.sleep(20 * (attempt + 1))

    if not text:
        print("FAILED:", out_path)
        continue

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("saved:", out_path, "-", len(text), "characters")
    time.sleep(5)

print("done")