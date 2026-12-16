import re
import unicodedata
from pypdf import PdfReader

reader = PdfReader("data/labor_law_14_2025.pdf")


def clean(raw):
    t = unicodedata.normalize("NFKC", raw)
    t = t.replace("ـ", "")                         # stretch character
    t = t.replace("ی", "ى").replace("ې", "ى")      # Persian ya -> Arabic alef maqsura
    t = re.sub(r"\s+([\u064B-\u0652])", r"\1", t)  # space before a diacritic
    t = re.sub(r"[\u064B-\u0652]", "", t)          # remove diacritics entirely
    t = re.sub(r"(?m)^.*الجريدة الرسمية.*$", "", t)  # gazette header line
    t = re.sub(r"[ \t]+", " ", t)
    return t.strip()


# find lines that start an article, in pages 10 to 14
for p in range(10, 15):
    text = clean(reader.pages[p].extract_text())
    for line in text.split("\n"):
        if "مادة" in line:
            print(f"page {p}:", line)