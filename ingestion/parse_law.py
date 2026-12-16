import bisect
import json
import re
import unicodedata
from pypdf import PdfReader

PDF_PATH = "data/labor_law_14_2025.pdf"
OUT_PATH = "data/labor_law_articles.json"
LAW_NAME = "قانون العمل رقم 14 لسنة 2025"

# Arabic-Indic and Persian digits -> normal digits
DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
DIGITS.update({ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")})


def fix_numbers(text):
    """Convert digits, and flip each number back (the PDF stores them reversed)."""
    return re.sub(
        r"[٠-٩۰-۹]+",
        lambda m: m.group().translate(DIGITS)[::-1],
        text,
    )


def clean(raw):
    t = unicodedata.normalize("NFKC", raw)
    t = t.replace("ـ", "")
    t = t.replace("ی", "ى").replace("ې", "ى")
    t = re.sub(r"\s+([\u064B-\u0652])", r"\1", t)
    t = re.sub(r"[\u064B-\u0652]", "", t)
    # gazette header, whether the PDF spells it with ي or ى
    t = re.sub(r"(?m)^.*الجر[يى]دة\s+الرسم[يى]ة.*$", "", t)
    t = fix_numbers(t)
    t = re.sub(r"(?m)^\s*\d+\s*$", "", t)              # lines that are only a page number
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()


# 1) read all pages, remember where each page starts in the full text
reader = PdfReader(PDF_PATH)
full = ""
page_starts = []
for page in reader.pages:
    page_starts.append(len(full))
    full += clean(page.extract_text() or "") + "\n"

# 2) find the article headings, e.g.  مادة )10( :
HEADING = re.compile(r"(?m)^مادة\s*[()]\s*(\d+)\s*(مكرر[^()\n]*)?[()]")
matches = list(HEADING.finditer(full))

# 3) cut the text between one heading and the next, repairing scrambled numbers
articles = []
prev = 0
for i, m in enumerate(matches):
    end = matches[i + 1].start() if i + 1 < len(matches) else len(full)
    num = int(m.group(1))
    suffix = (m.group(2) or "").strip()
    expected = prev + 1
    if not suffix and num != expected and sorted(str(num)) == sorted(str(expected)):
        num = expected          # same digits, wrong order -> use the expected number
    label = f"مادة ({num}{' ' + suffix if suffix else ''})"
    body = HEADING.sub(label, full[m.start():end].strip(), count=1)
    articles.append(
        {
            "law": LAW_NAME,
            "article": num,
            "suffix": suffix,
            "page": bisect.bisect_right(page_starts, m.start()),
            "text": body,
        }
    )
    if not suffix:
        prev = num

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(articles, f, ensure_ascii=False, indent=2)

# 4) report, so we can check the result
print("articles found:", len(articles))

prev = 0
problems = 0
for a in articles:
    if not a["suffix"]:
        if a["article"] != prev + 1:
            print(f"jump: {prev} -> {a['article']} (page {a['page']})")
            problems += 1
        prev = a["article"]
print("sequence OK" if problems == 0 else f"{problems} jumps left")

for wanted in (145, 278):
    for a in articles:
        if a["article"] == wanted:
            print(f"\n--- article {wanted}, page {a['page']} ---")
            print(a["text"][:300])
            break