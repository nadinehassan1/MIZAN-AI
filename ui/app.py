import html
import os
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import segno
import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from graph.build import build_graph
from graph.edges import THRESHOLD
from ui import theme

try:
    from graph.baseline import run_baseline
except ModuleNotFoundError:
    run_baseline = None   # the comparison switch stays hidden until the baseline is in the project

st.set_page_config(page_title="MIZAN AI | ميزان", page_icon="⚖️", layout="wide")

# Settings come from .env locally, and from the app's Secrets settings on Streamlit Cloud.
#   GOOGLE_API_KEY: the Gemini key
#   APP_URL:        the public link of the app; when set, a "scan to try" QR code is shown
load_dotenv()
for _key in ("GOOGLE_API_KEY", "APP_URL"):
    try:
        if not os.getenv(_key) and _key in st.secrets:
            os.environ[_key] = st.secrets[_key]
    except Exception:
        pass   # no secrets file when running locally
APP_URL = os.getenv("APP_URL", "").strip()


@st.cache_data
def qr_svg(url, scale=6):
    """The QR code for url, as inline SVG (dark on white, so every phone camera reads it)."""
    return segno.make(url, error="m").svg_inline(scale=scale, dark="#0b1220", light="#ffffff", border=2, omitsize=True)


# Full-screen QR code for a projector: open the app link with ?view=qr
if APP_URL and st.query_params.get("view") == "qr":
    st.markdown(
        f"""
        <style>header, section[data-testid="stSidebar"] {{ display: none; }}
        .stApp {{ background: #FFD468; }}
        .big-qr svg {{ width: min(56vh, 80vw); height: auto; display: block; }}</style>
        <div style="direction:rtl; text-align:center; margin-top:0; font-family:'Cairo',sans-serif;">
          <div style="font-size:clamp(34px, 6vh, 64px); font-weight:800; color:#13203D;">MIZAN AI ⚖️</div>
          <div style="font-size:clamp(18px, 3.2vh, 30px); color:#13203D; margin:4px 0 18px;">
            امسح الكود واسأل ميزان عن حقوقك في الشغل أو كمستهلك</div>
          <div class="big-qr" style="display:inline-block; padding:18px; background:#fff; border-radius:24px;">{qr_svg(APP_URL, 10)}</div>
          <div style="font-size:clamp(15px, 2.4vh, 22px); color:#3D3313; margin-top:14px; direction:ltr;">{html.escape(APP_URL)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

st.markdown(theme.css(st.session_state.get("look", "light")), unsafe_allow_html=True)

SAMPLES = [
    "كم مدة الإجازة السنوية؟",
    "تم فصلي من العمل بدون سبب",
    "اشتريت موبايل بيهنج وعايز أرجعه",
    "المدير بتاعي بيزعق فيا طول الوقت",
    "مرحبا",
    "هل أرفع قضية على صاحب العمل؟",
    "عايز أطرد المستأجر من شقتي",
]

PHONE_SAMPLES = [
    "تم فصلي من العمل بدون سبب",
    "اشتريت موبايل بيهنج وعايز أرجعه",
    "كم مدة الإجازة السنوية؟",
    "هل أرفع قضية على صاحب العمل؟",
]

ICONS = {
    "Router": "🧭", "Retrieve": "🔎", "Generate": "✍️", "Evaluate": "⚖️",
    "Rewrite": "🔁", "Human review": "👤", "Give up": "⛔",
    "Chitchat": "💬", "Out of scope": "🚫",
}

# one card per graph node in the live journey: (icon, Arabic name)
STATIONS = {
    "router": ("🧭", "فهم السؤال"),
    "retrieve": ("🔎", "البحث في القانون"),
    "generate": ("✍️", "كتابة الإجابة"),
    "evaluate": ("⚖️", "التحقق من الإجابة"),
    "rewrite": ("🔁", "إعادة صياغة البحث"),
    "human_review": ("👤", "المراجعة البشرية"),
    "give_up": ("⛔", "توقف"),
    "chitchat": ("💬", "رد مباشر"),
    "out_of_scope": ("🚫", "اعتذار"),
}
ROUTE_AR = {"legal": "سؤال قانوني", "chitchat": "حديث عام", "out_of_scope": "خارج النطاق"}
LAW_AR = {"labor": "قانون العمل", "consumer": "حماية المستهلك", "all": "القانونان"}
DECISION_AR = {"approve": "تمت الموافقة", "edit": "أُرسلت نسخة معدّلة", "reject": "تم الرفض"}
PAUSE_STEP = {"icon": "⏸️", "name": "بانتظار المراجع", "detail": "توقف التنفيذ", "kind": "pause"}


@st.cache_resource
def get_app():
    # cached so the checkpointer (the graph's memory) survives Streamlit reruns
    return build_graph()


@st.cache_resource
def get_executor():
    # runs the baseline chatbot in the background while MIZAN's graph streams
    return ThreadPoolExecutor(max_workers=2)


app = get_app()

for key, default in (("history", []), ("pending", None), ("queued", None), ("compare", False)):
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


def step_from_update(node, update):
    """Turn one node's state update into a card for the live journey."""
    icon, name = STATIONS.get(node, ("•", node))
    detail, kind = "", ""
    if node == "router":
        route = update.get("route", "")
        detail = ROUTE_AR.get(route, route)
        if route == "legal":
            detail += " · " + LAW_AR.get(update.get("law_filter", "all"), "")
    elif node == "retrieve":
        arts = []
        for d in update.get("documents", []):
            if d.metadata["article"] not in arts:
                arts.append(d.metadata["article"])
        detail = "المواد " + "، ".join(str(a) for a in arts[:4]) if arts else "لا توجد نتائج"
    elif node == "generate":
        detail = "مسودة جاهزة"
    elif node == "evaluate":
        score = update.get("eval_score", 0.0)
        detail = f"الدرجة {score:.2f}"
        kind = "ok" if score >= THRESHOLD else "bad"
    elif node == "rewrite":
        detail = f"المحاولة {update.get('retry_count', 1)}"
        kind = "retry"
    elif node == "human_review":
        decision = update.get("human_decision", "")
        detail = DECISION_AR.get(decision, decision)
        kind = "bad" if decision == "reject" else "ok"
    elif node == "give_up":
        detail, kind = "لا توجد مواد كافية", "bad"
    elif node == "chitchat":
        detail = "بدون بحث"
    elif node == "out_of_scope":
        detail, kind = "رفض الإجابة", "bad"
    return {"icon": icon, "name": name, "detail": detail, "kind": kind}


def journey_html(steps, working=False):
    cards = [
        f'<div class="station {s["kind"]}"><div class="s-ico">{s["icon"]}</div>'
        f'<div class="s-name">{html.escape(s["name"])}</div>'
        f'<div class="s-det">{html.escape(s["detail"])}</div></div>'
        for s in steps
    ]
    if working:
        cards.append('<div class="station working"><div class="s-ico">⏳</div>'
                     '<div class="s-name">جارٍ العمل…</div><div class="s-det"></div></div>')
    return '<div class="journey">' + '<span class="arrow">←</span>'.join(cards) + "</div>"


def stream_graph(graph_input, config, steps, box, on_route=None):
    """Run the graph step by step and redraw the journey after every node."""
    box.markdown(journey_html(steps, working=True), unsafe_allow_html=True)
    for chunk in app.stream(graph_input, config, stream_mode="updates"):
        for node, update in chunk.items():
            if node == "__interrupt__":          # the graph paused at human_review
                steps.append(PAUSE_STEP)
                continue
            if node == "human_review" and steps and steps[-1]["kind"] == "pause":
                steps.pop()                      # the pause card becomes the decision card
            steps.append(step_from_update(node, update or {}))
            if node == "router" and on_route:
                on_route(update["route"])
        box.markdown(journey_html(steps, working=True), unsafe_allow_html=True)
    box.markdown(journey_html(steps), unsafe_allow_html=True)


def baseline_result(future):
    try:
        docs, answer, seconds = future.result(timeout=180)
        return {"answer": answer, "sources": sources_of({"documents": docs}), "seconds": seconds}
    except Exception as e:
        return {"error": str(e)[:200]}


def after_run(question, config, extra):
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
            "extra": extra,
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
                **extra,
            }
        )


def run_question(question):
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    steps = []
    futures = []

    def on_route(route):
        # the "normal chatbot" answers in parallel, for every question except small talk
        if st.session_state.compare and route != "chitchat":
            futures.append(get_executor().submit(run_baseline, question))

    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        box = st.empty()
        t0 = time.time()
        try:
            stream_graph({"question": question, "retry_count": 0, "trace": []},
                         config, steps, box, on_route)
        except Exception as e:
            st.error(f"حدث خطأ: {str(e)[:300]}")
            return False
        extra = {"steps": steps, "seconds": time.time() - t0}
        if futures:
            with st.spinner("الشات بوت العادي يكتب إجابته..."):
                extra["baseline"] = baseline_result(futures[0])
    after_run(question, config, extra)
    return True


def resume(decision, edit_text=""):
    p = st.session_state.pending
    box = st.empty()
    try:
        stream_graph(Command(resume={"decision": decision, "edit": edit_text}),
                     p["config"], p["extra"]["steps"], box)
        after_run(p["question"], p["config"], p["extra"])
        return True
    except Exception as e:
        st.error(f"حدث خطأ: {str(e)[:300]}")
        return False


def show_baseline(base, route):
    st.markdown('<div class="vs-head base">🤖 شات بوت عادي</div>', unsafe_allow_html=True)
    st.caption("بحث واحد ثم إجابة: بدون توجيه، بدون تحقق، بدون مراجعة بشرية")
    if "error" in base:
        st.warning(f"تعذر تشغيل الشات بوت العادي: {base['error']}")
        return
    if route == "out_of_scope":
        st.markdown('<div class="warn">⚠️ لم يكتشف أن السؤال خارج نطاقه: بحث وكتب ردا، بينما اعتذر ميزان قبل البحث</div>',
                    unsafe_allow_html=True)
    st.markdown(base["answer"])
    st.markdown(chips_html(base["sources"]), unsafe_allow_html=True)
    st.caption(f"⏱️ {base['seconds']:.1f} ث")


def show_answer(item, answer, paused=False):
    """Badges, the journey, then MIZAN's answer (next to the baseline's, if there is one)."""
    st.markdown(badges_html(item["route"], item["retries"]), unsafe_allow_html=True)
    if item.get("steps"):
        st.markdown(journey_html(item["steps"]), unsafe_allow_html=True)
    base = item.get("baseline")
    if base:
        col_mizan, col_base = st.columns(2, gap="medium")
    else:
        col_mizan, col_base = st.container(), None
    with col_mizan:
        if base:
            st.markdown('<div class="vs-head mizan">⚖️ ميزان</div>', unsafe_allow_html=True)
        if paused:
            st.markdown(
                '<div class="pause">⏸️ تم إيقاف التنفيذ مؤقتا: الإجابة بانتظار موافقة المراجع البشري قبل إرسالها</div>',
                unsafe_allow_html=True,
            )
        st.markdown(answer)
        st.markdown(chips_html(item["sources"]), unsafe_allow_html=True)
        if "seconds" in item:
            st.caption(f"⏱️ {item['seconds']:.1f} ث")
    if col_base:
        with col_base:
            show_baseline(base, item["route"])


pending = st.session_state.pending

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### ⚖️ MIZAN AI")
    st.caption("المساعد القانوني المصري")
    c1, c2 = st.columns(2)
    c1.metric("القوانين", "2")
    c2.metric("المواد", "374")
    st.caption("قانون العمل 14 لسنة 2025 • قانون حماية المستهلك 181 لسنة 2018")
    if APP_URL:
        st.markdown(
            f'<div class="qr-box"><div class="qr-title">📱 جرّبه من موبايلك</div>'
            f'<div class="qr-img">{qr_svg(APP_URL)}</div></div>',
            unsafe_allow_html=True,
        )
    if run_baseline:
        st.toggle(
            "🤖 قارن مع شات بوت عادي",
            key="compare",
            disabled=pending is not None,
            help="يعرض بجانب إجابة ميزان إجابة نظام RAG عادي (بحث واحد ثم إجابة) لنفس السؤال. "
                 "يضاعف عدد طلبات النموذج.",
        )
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
with st.container(key="theme_bar"):
    st.segmented_control("ألوان الصفحة", list(theme.LOOKS), format_func=theme.LOOKS.get, default="light",
                         required=True, key="look", label_visibility="collapsed")

st.markdown(
    f"""
    <div class="hero">
      <div>
        <div class="brand">ميزان AI</div>
        <div class="tag">اعرف حقك في الشغل وكمستهلك، من نص القانون المصري</div>
        <div class="meta">
          <span class="pill">🧭 توجيه ذكي للسؤال</span>
          <span class="pill">🔁 تصحيح ذاتي</span>
          <span class="pill">👤 مراجعة بشرية قبل الإرسال</span>
        </div>
      </div>
      {theme.SCALE}
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.history and not pending:
    st.markdown(
        """
        <div class="features">
          <div class="feature f1"><div class="ico">🧭</div><div class="ttl">توجيه ذكي</div>
            <div class="dsc">يفهم نية سؤالك ويختار المسار والقانون المناسب، أو يعتذر إن كان خارج النطاق.</div></div>
          <div class="feature f2"><div class="ico">🔁</div><div class="ttl">تصحيح ذاتي</div>
            <div class="dsc">يقيّم نتائج البحث، ويعيد صياغة السؤال والبحث إذا لم تكن كافية.</div></div>
          <div class="feature f3"><div class="ico">👤</div><div class="ttl">مراجعة بشرية</div>
            <div class="dsc">يتوقف التنفيذ لموافقة مراجع قبل إرسال أي إجابة قانونية.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # on phones the sidebar is hidden, so offer a few questions right here
    with st.container(key="phone_samples"):
        st.markdown("**جرّب سؤال من دول، أو اكتب سؤالك تحت 👇**")
        for i, s in enumerate(PHONE_SAMPLES):
            if st.button(s, key=f"phone_sample_{i}", use_container_width=True):
                st.session_state.queued = s

question = st.chat_input("اكتب سؤالك هنا...", disabled=pending is not None)
if st.session_state.queued and pending is None:
    question = st.session_state.queued
    st.session_state.queued = None

# ------------------------------------------------------------ conversation
for item in st.session_state.history:
    with st.chat_message("user"):
        st.write(item["question"])
    with st.chat_message("assistant"):
        show_answer(item, item["answer"])
        show_trace(item["trace"])

# a new question runs live at the bottom of the conversation
if question:
    if run_question(question):
        st.rerun()

if pending:
    p = pending
    with st.chat_message("user"):
        st.write(p["question"])
    with st.chat_message("assistant"):
        show_answer({**p, **p["extra"]}, p["payload"]["answer"], paused=True)
        st.caption(f"درجة التقييم الآلي: {p['payload']['score']:.2f}")
        show_trace(p["trace"], expanded=False)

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