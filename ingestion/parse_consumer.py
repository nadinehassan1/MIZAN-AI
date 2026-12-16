import glob
import json
import re
import unicodedata

RAW_DIR = "data/consumer_raw"
OUT_PATH = "data/consumer_law_articles.json"
LAW_NAME = "قانون حماية المستهلك رقم 181 لسنة 2018"

DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
DIGITS.update({ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")})

HEADING = re.compile(r"^مادة\s*\(\s*(\d+)\s*(مكرر[^()]*)?\)")
SECTION = re.compile(r"^(الباب|الفصل|الفرع)\s")


def clean(raw):
    t = unicodedata.normalize("NFKC", raw)
    t = t.replace("ـ", "")
    t = re.sub(r"[\u064B-\u0652]", "", t)      # remove diacritics
    t = t.translate(DIGITS)                     # digits only, no flipping needed here
    t = re.sub(r"[ \t]+", " ", t)
    return t


# 1) read all batch files in page order and join them
files = sorted(glob.glob(f"{RAW_DIR}/pages_*.txt"))
print("files:", len(files))
full = "\n".join(clean(open(f, encoding="utf-8").read()) for f in files)
lines = full.split("\n")

# 2) walk through the lines and build the articles
articles = []
current = None
section = ""
i = 0
while i < len(lines):
    line = lines[i].strip()
    i += 1
    if not line:
        continue

    m = HEADING.match(line)
    if m:
        if current:
            articles.append(current)
        num = int(m.group(1))
        suffix = (m.group(2) or "").strip()
        label = f"مادة ({num}{' ' + suffix if suffix else ''})"
        current = {
            "law": LAW_NAME,
            "article": num,
            "suffix": suffix,
            "section": section,
            "text": HEADING.sub(label, line, count=1),
        }
    elif SECTION.match(line) and len(line) < 40:
        title = line
        nxt = lines[i].strip() if i < len(lines) else ""
        if nxt and len(nxt) < 40 and not HEADING.match(nxt):
            title += " - " + nxt
            i += 1
        section = title
    elif current:
        current["text"] += "\n" + line
    # lines before the first article (the issuing articles) are skipped on purpose

if current:
    articles.append(current)

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(articles, f, ensure_ascii=False, indent=2)

# 3) report
print("articles found:", len(articles))
prev = 0
problems = 0
for a in articles:
    if not a["suffix"]:
        if a["article"] != prev + 1:
            print(f"jump: {prev} -> {a['article']}")
            problems += 1
        prev = a["article"]
print("sequence OK" if problems == 0 else f"{problems} jumps")
print("last article number:", prev)

short = [a["article"] for a in articles if len(a["text"]) < 40]
print("very short articles (maybe broken):", short)

for wanted in (1, 20):
    for a in articles:
        if a["article"] == wanted:
            print(f"\n--- article {wanted} | {a['section']} ---")
            print(a["text"][:300])
            break