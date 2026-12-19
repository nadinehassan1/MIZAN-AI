import html
import os
import sys
import uuid
import qrcode
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from io import BytesIO
import streamlit as st
from langgraph.types import Command
from ingestion.initialize_db import initialize_database
from graph.build import build_graph

st.set_page_config(page_title="MIZAN AI | ميزان", page_icon="⚖️", layout="wide")

# MIZAN AI QR Code
APP_URL = "https://mizan-ai-7ujavnxzuywrsd35ueyywg.streamlit.app/"

qr = qrcode.QRCode(box_size=8, border=2)
qr.add_data(APP_URL)
qr.make(fit=True)

qr_image = qr.make_image(fill_color="black", back_color="white")

buffer = BytesIO()
qr_image.save(buffer, format="PNG")

st.sidebar.markdown("### 📱 شارك MIZAN AI")
st.sidebar.image(buffer.getvalue(), caption="Scan to open MIZAN AI")


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
html, body, .stApp, [class*="st-"] { font-family: 'Cairo', sans-serif; }
[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
.stApp {
  background:
    radial-gradient(900px 500px at 85% -10%, rgba(212,168,79,0.13), transparent 60%),
    radial-gradient(800px 500px at -10% 10%, rgba(60,100,200,0.14), transparent 60%),
    #0b1220;
}
header[data-testid="stHeader"] { background: transparent; }
section[data-testid="stSidebar"] { background: #0e1626; border-right: 1px solid #1f2b45; }

.hero {
  direction: rtl; text-align: right; padding: 26px 30px; margin-bottom: 18px;
  border-radius: 20px; border: 1px solid #2a3858;
  background: linear-gradient(135deg, #14203a 0%, #0f1830 60%, #1a2540 100%);
  box-shadow: 0 10px 40px rgba(0,0,0,0.35);
}
.hero .brand { font-size: 40px; font-weight: 800; letter-spacing: 1px; color: #f1d58a; line-height: 1.1; }
.hero .brand span { color: #e8ecf4; font-weight: 600; }
.hero .tag { margin-top: 8px; color: #aab6d3; font-size: 17px; }
.hero .meta { margin-top: 14px; display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-start; }
.pill { font-size: 13px; padding: 4px 12px; border-radius: 999px; border: 1px solid #33466e; color: #c9d4ee; background: #16223d; }

.features { direction: rtl; display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 6px 0 18px; }
.feature { padding: 18px; border-radius: 16px; border: 1px solid #25324f; background: #101a30; text-align: right; }
.feature .ico { font-size: 26px; }
.feature .ttl { font-weight: 700; margin-top: 6px; color: #f1d58a; }
.feature .dsc { font-size: 14px; color: #9fb0d3; margin-top: 4px; }

.badges { direction: rtl; display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.badge { font-size: 13px; font-weight: 600; padding: 4px 12px; border-radius: 999px; }
.badge.legal { background: rgba(212,168,79,0.15); color: #f1d58a; border: 1px solid rgba(212,168,79,0.5); }
.badge.chat { background: rgba(80,140,255,0.14); color: #9cc0ff; border: 1px solid rgba(80,140,255,0.45); }
.badge.oos { background: rgba(255,90,90,0.12); color: #ff9c9c; border: 1px solid rgba(255,90,90,0.45); }
.badge.retry { background: rgba(170,120,255,0.14); color: #cdb4ff; border: 1px solid rgba(170,120,255,0.45); }

.chips { direction: rtl; display: flex; gap: 8px; flex-wrap: wrap; margin: 10px 0 4px; }
.chip { font-size: 13px; padding: 4px 11px; border-radius: 8px; background: #16223d; color: #c9d4ee; border: 1px solid #2d3d63; }
.chip b { color: #f1d58a; }

.pause {
  direction: rtl; text-align: right; padding: 12px 16px; border-radius: 12px; margin-bottom: 10px;
  border: 1px solid rgba(255,190,70,0.6); background: rgba(255,190,70,0.10); color: #ffd98a; font-weight: 600;
}
.trace { direction: ltr; text-align: left; border-left: 2px solid #2a3858; margin: 6px 0 6px 8px; padding-left: 14px; }
.step { display: flex; gap: 10px; padding: 6px 0; font-size: 14px; color: #c9d4ee; }
.step .ico { width: 24px; }
.step b { color: #f1d58a; margin-right: 4px; }
.step .rest { unicode-bidi: plaintext; color: #aab6d3; }

[data-testid="stChatMessage"] { direction: rtl; text-align: right; background: rgba(16,26,48,0.75);
  border: 1px solid #22304f; border-radius: 16px; padding: 14px 18px; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { line-height: 1.9; }
[data-testid="stExpander"] { direction: ltr; text-align: left; border-radius: 12px; border: 1px solid #22304f; }
.stButton > button { border-radius: 12px; border: 1px solid #2d3d63; background: #131f38; color: #e8ecf4; transition: all .15s; }
.stButton > button:hover { border-color: #d4a84f; color: #f1d58a; transform: translateY(-1px); }
.foot { direction: rtl; text-align: center; color: #6f7fa3; font-size: 12px; margin-top: 18px; }
@media (max-width: 800px) { .features { grid-template-columns: 1fr; } }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

SAMPLES = [
    "كم مدة الإجازة السنوية؟",
    "تم فصلي من العمل بدون سبب",
    "اشتريت موبايل بيهنج وعايز أرجعه",
    "المدير بتاعي بيزعق فيا طول الوقت",
    "مرحبا",
    "هل أرفع قضية على صاحب العمل؟",
    "عايز أطرد المستأجر من شقتي",
]

ICONS = {
    "Router": "🧭", "Retrieve": "🔎", "Generate": "✍️", "Evaluate": "⚖️",
    "Rewrite": "🔁", "Human review": "👤", "Give up": "⛔",
    "Chitchat": "💬", "Out of scope": "🚫", "Finalize": "✅",
}


@st.cache_resource
def initialize_app():
    initialize_database()
    return build_graph()


app = initialize_app()
for key, default in (("history", []), ("pending", None), ("queued", None)):
    if key not in st.session_state:
        st.session_state[key] = default


def badges_html(route, retries=0):
    kinds = {
        "legal": ("🔎 سؤال قانوني", "legal"),
        "chitchat": ("💬 حديث عام", "chat"),
        "out_of_scope": ("🚫 خارج النطاق", "oos"),
    }
    label, cls = kinds.get(route, (route, "chat"))
    out = f'<span class="badge {cls}">{label}</span>'
    if retries:
        out += f'<span class="badge retry">🔁 إعادة المحاولة × {retries}</span>'
    return f'<div class="badges">{out}</div>'


def chips_html(sources):
    if not sources:
        return ""
    chips = "".join(f'<span class="chip">{html.escape(s)}</span>' for s in sources)
    return f'<div class="chips">{chips}</div>'


def trace_html(trace):
    rows = ""
    for line in trace:
        icon = next((v for k, v in ICONS.items() if line.startswith(k)), "•")
        head, _, rest = line.partition(":")
        rows += (
            f'<div class="step"><span class="ico">{icon}</span>'
            f'<div><b>{html.escape(head)}</b><span class="rest">{html.escape(rest)}</span></div></div>'
        )
    return f'<div class="trace">{rows}</div>'


def sources_of(values):
    out = []
    for d in values.get("documents", []):
        m = d.metadata
        law = "قانون العمل" if m["law_key"] == "labor" else "حماية المستهلك"
        label = f"{law} · مادة {m['article']}"
        if label not in out:
            out.append(label)
    return out


def show_trace(trace, expanded=False):
    with st.expander("🧭 مسار تفكير الوكيل (Agent trace)", expanded=expanded):
        st.markdown(trace_html(trace), unsafe_allow_html=True)


def after_run(question, config):
    snap = app.get_state(config)
    values = snap.values
    if snap.next:   # the graph is paused at the human review node
        st.session_state.pending = {
            "question": question,
            "config": config,
            "payload": snap.tasks[0].interrupts[0].value,
            "trace": values.get("trace", []),
            "route": values.get("route", "legal"),
            "retries": values.get("retry_count", 0),
            "sources": sources_of(values),
        }
    else:
        st.session_state.pending = None
        st.session_state.history.append(
            {
                "question": question,
                "answer": values.get("final_answer", ""),
                "trace": values.get("trace", []),
                "route": values.get("route", ""),
                "retries": values.get("retry_count", 0),
                "sources": sources_of(values),
            }
        )


def run_question(question):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    try:
        with st.spinner("ميزان يفكّر..."):
            app.invoke({"question": question, "retry_count": 0, "trace": []}, config)
        after_run(question, config)
        return True
    except Exception as e:
        st.error(f"حدث خطأ: {str(e)[:300]}")
        return False


def resume(decision, edit_text=""):
    p = st.session_state.pending
    try:
        with st.spinner("استئناف التنفيذ..."):
            app.invoke(Command(resume={"decision": decision, "edit": edit_text}), p["config"])
        after_run(p["question"], p["config"])
        return True
    except Exception as e:
        st.error(f"حدث خطأ: {str(e)[:300]}")
        return False


pending = st.session_state.pending

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### ⚖️ MIZAN AI")
    st.caption("المساعد القانوني المصري")
    c1, c2 = st.columns(2)
    c1.metric("القوانين", "2")
    c2.metric("المواد", "374")
    st.caption("قانون العمل 14 لسنة 2025 • قانون حماية المستهلك 181 لسنة 2018")
    st.markdown("**جرّب هذه الأسئلة**")
    for s in SAMPLES:
        if st.button(s, use_container_width=True, disabled=pending is not None):
            st.session_state.queued = s
    st.divider()
    if st.button("🗑️ محادثة جديدة", use_container_width=True):
        st.session_state.history = []
        st.session_state.pending = None
        st.rerun()

# --------------------------------------------------------------------- hero
st.markdown(
    """
    <div class="hero">
      <div class="brand">MIZAN <span>AI</span> ⚖️</div>
      <div class="tag">ميزان: مساعدك لفهم حقوقك في العمل وكمستهلك، من نصوص القانون المصري مباشرة</div>
      <div class="meta">
        <span class="pill">🧭 توجيه ذكي للسؤال</span>
        <span class="pill">🔁 تصحيح ذاتي</span>
        <span class="pill">👤 مراجعة بشرية قبل الإرسال</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.history and not pending:
    st.markdown(
        """
        <div class="features">
          <div class="feature"><div class="ico">🧭</div><div class="ttl">توجيه ذكي</div>
            <div class="dsc">يفهم نية سؤالك ويختار المسار والقانون المناسب، أو يعتذر إن كان خارج النطاق.</div></div>
          <div class="feature"><div class="ico">🔁</div><div class="ttl">تصحيح ذاتي</div>
            <div class="dsc">يقيّم نتائج البحث، ويعيد صياغة السؤال والبحث إذا لم تكن كافية.</div></div>
          <div class="feature"><div class="ico">👤</div><div class="ttl">مراجعة بشرية</div>
            <div class="dsc">يتوقف التنفيذ لموافقة مراجع قبل إرسال أي إجابة قانونية.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

question = st.chat_input("اكتب سؤالك هنا...", disabled=pending is not None)
if st.session_state.queued and pending is None:
    question = st.session_state.queued
    st.session_state.queued = None
if question:
    if run_question(question):
        st.rerun()

# ------------------------------------------------------------ conversation
for item in st.session_state.history:
    with st.chat_message("user"):
        st.write(item["question"])
    with st.chat_message("assistant"):
        st.markdown(badges_html(item["route"], item["retries"]), unsafe_allow_html=True)
        st.markdown(item["answer"])
        st.markdown(chips_html(item["sources"]), unsafe_allow_html=True)
        show_trace(item["trace"])

if pending:
    p = pending
    with st.chat_message("user"):
        st.write(p["question"])
    with st.chat_message("assistant"):
        st.markdown(badges_html(p["route"], p["retries"]), unsafe_allow_html=True)
        st.markdown(
            '<div class="pause">⏸️ تم إيقاف التنفيذ مؤقتا: الإجابة بانتظار موافقة المراجع البشري قبل إرسالها</div>',
            unsafe_allow_html=True,
        )
        st.markdown(p["payload"]["answer"])
        st.markdown(chips_html(p["sources"]), unsafe_allow_html=True)
        st.caption(f"درجة التقييم الآلي: {p['payload']['score']:.2f}")
        show_trace(p["trace"], expanded=True)

        edited = st.text_area("تعديل الإجابة (اختياري)", value=p["payload"]["answer"], height=220)
        c1, c2, c3 = st.columns(3)
        if c1.button("✅ موافقة وإرسال", use_container_width=True):
            if resume("approve"):
                st.rerun()
        if c2.button("✏️ إرسال النسخة المعدّلة", use_container_width=True):
            if resume("edit", edited):
                st.rerun()
        if c3.button("❌ رفض الإجابة", use_container_width=True):
            if resume("reject"):
                st.rerun()

st.markdown(
    '<div class="foot">MIZAN AI • معلومات عامة وليست استشارة قانونية • المصدر: نصوص القانون المصري</div>',
    unsafe_allow_html=True,
)