"""The look of the app: light and dark palettes over one shared stylesheet.

Every colour is a CSS variable, so switching theme only swaps the palette.
The light palette matches .streamlit/config.toml.
"""

LIGHT = {
    "bg": "#FBF7EE", "side": "#FFFFFF", "panel": "#FFFFFF", "line": "#E8DCC2",
    "text": "#13203D", "muted": "#56617C", "accent": "#8A5A00", "gold": "#F2B632",
    "hero": "linear-gradient(120deg, #FFE08A 0%, #FFC94D 55%, #FFB238 100%)",
    "hero-text": "#13203D", "hero-sub": "#3D3313", "pill": "rgba(255,255,255,.65)",
    "teal": "#0B7F72", "teal-bg": "#DDF6F1", "violet": "#5B3FD1", "violet-bg": "#ECE7FF",
    "coral": "#C2412D", "coral-bg": "#FFE7E1", "blue": "#1F5FBF", "blue-bg": "#E3EEFF",
    "amber": "#8A5A00", "amber-bg": "#FFF1CC", "shadow": "0 6px 18px rgba(19,32,61,.08)",
    "metal-hi": "#35508F", "metal": "#1F3364", "metal-lo": "#13203D", "qr": "#FFF1CC",
}

# the app's original navy and gold look
DARK = {
    "bg": "#0B1220", "side": "#0E1626", "panel": "#101A30", "line": "#2A3858",
    "text": "#E8ECF4", "muted": "#AAB6D3", "accent": "#F1D58A", "gold": "#D4A84F",
    "hero": "linear-gradient(135deg, #14203A 0%, #0F1830 60%, #1A2540 100%)",
    "hero-text": "#F1D58A", "hero-sub": "#C9D4EE", "pill": "#16223D",
    "teal": "#8FE0B4", "teal-bg": "#13282F", "violet": "#CDB4FF", "violet-bg": "#211F45",
    "coral": "#FF9C9C", "coral-bg": "#2A1B2D", "blue": "#C9D4EE", "blue-bg": "#16223D",
    "amber": "#F1D58A", "amber-bg": "#292928", "shadow": "0 10px 40px rgba(0,0,0,.35)",
    "metal-hi": "#FFE7A3", "metal": "#E5B955", "metal-lo": "#B98A2E", "qr": "#1C2129",
}

BASE = """
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
html, body, .stApp, [class*="st-"] { font-family: 'Cairo', sans-serif; }
[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }

/* Streamlit's own widgets */
.stApp { background: var(--bg); color: var(--text); }
header[data-testid="stHeader"] { background: transparent; }
header[data-testid="stHeader"] button, [data-testid="stSidebar"] button [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] * { color: var(--text); }
section[data-testid="stSidebar"] { background: var(--side); border-right: 1px solid var(--line); }
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] *,
.stApp [data-testid="stMetricValue"], .stApp h3 { color: var(--text); }
.stApp [data-testid="stMetricLabel"] *, .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] * { color: var(--muted) !important; opacity: 1; }
[data-testid="stMetricValue"] { font-weight: 800; }
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: var(--bg); }
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] [data-baseweb] { background: var(--panel) !important; }
[data-testid="stChatInput"] > div { border: 2px solid var(--gold); border-radius: 16px; }
[data-testid="stChatInput"] textarea { direction: rtl; }
.stTextArea textarea, .stTextArea div:has(> textarea) { background: var(--bg) !important; border-color: var(--line) !important; }
.stTextArea textarea { direction: rtl; }
.stApp textarea { color: var(--text) !important; -webkit-text-fill-color: var(--text); caret-color: var(--text); }
.stApp textarea::placeholder { color: var(--muted) !important; -webkit-text-fill-color: var(--muted); }
[data-testid="stExpander"] details { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; direction: ltr; text-align: left; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary:hover { color: var(--text); background: transparent; }
.stApp hr { border-color: var(--line); }
.stButton > button { border-radius: 12px; border: 1px solid var(--line); background: var(--panel); color: var(--text);
  transition: transform .15s, border-color .15s, background .15s; }
.stButton > button:hover { border-color: var(--gold); background: var(--amber-bg); color: var(--text); transform: translateY(-2px); }
.stButton > button:disabled { background: var(--panel); color: var(--muted); opacity: .6; transform: none; }
[data-testid="stChatMessage"] { direction: rtl; text-align: right; background: var(--panel);
  border: 1px solid var(--line); border-radius: 18px; padding: 14px 18px; box-shadow: var(--shadow); }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { line-height: 1.9; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] > :is(p, ul, ol, h1, h2, h3, h4),
[data-testid="stChatMessage"] li, [data-testid="stChatMessage"] [data-testid="stCaptionContainer"] { text-align: right; }
[data-testid="stChatMessage"] button p { text-align: center !important; }

/* colour switch, always visible above the page title */
.st-key-theme_bar { align-items: flex-end; }
.st-key-look button { background: var(--panel); border-color: var(--line); color: var(--text); }
.st-key-look button * { color: inherit !important; }
.st-key-look button:is([aria-checked="true"], [aria-pressed="true"], [data-selected], [kind$="Active"]) { background: var(--gold); border-color: var(--gold); color: #13203D; font-weight: 700; }
label:has(input[role="switch"]:not(:checked)) > div:first-of-type { background: var(--muted); }
label:has(input[role="switch"]) > div:first-of-type > div { background: #fff; }

/* hero */
.hero { direction: rtl; text-align: right; display: flex; align-items: center; justify-content: space-between; gap: 24px;
  padding: 24px 34px; margin-bottom: 18px; border-radius: 24px; background: var(--hero); box-shadow: var(--shadow); }
.hero .brand { font-size: 46px; font-weight: 800; color: var(--hero-text); line-height: 1.15; }
.hero .tag { margin-top: 6px; color: var(--hero-sub); font-size: 18px; font-weight: 600; }
.hero .meta { margin-top: 14px; display: flex; gap: 8px; flex-wrap: wrap; }
.pill { font-size: 14px; font-weight: 600; padding: 4px 14px; border-radius: 999px; background: var(--pill); color: var(--hero-sub); }

/* the 3D scale: turns slowly in space while the beam tips from side to side */
.scale3d { flex: 0 0 170px; perspective: 700px; }
.scale3d svg { width: 170px; height: auto; display: block; overflow: visible; animation: turn 9s ease-in-out infinite; }
.scale3d .beam { transform-origin: 100px 42px; animation: tip 6s ease-in-out infinite; }
.scale3d .pan { animation: untip 6s ease-in-out infinite; }
.scale3d .pan.l { transform-origin: 30px 42px; }
.scale3d .pan.r { transform-origin: 170px 42px; }
@keyframes turn { 0%, 100% { transform: rotateY(-24deg); } 50% { transform: rotateY(24deg); } }
@keyframes tip { 0%, 100% { transform: rotate(-6deg); } 50% { transform: rotate(6deg); } }
@keyframes untip { 0%, 100% { transform: rotate(6deg); } 50% { transform: rotate(-6deg); } }

/* feature cards: lift and tilt towards the pointer */
.features { direction: rtl; display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin: 6px 0 18px; perspective: 1100px; }
.feature { padding: 20px; border-radius: 20px; text-align: right; box-shadow: var(--shadow); transition: transform .25s ease-out; }
.feature:hover { transform: translateY(-6px) rotateX(6deg) rotateY(-4deg); }
.feature .ico { font-size: 34px; line-height: 1.2; }
.feature .ttl { font-weight: 800; font-size: 19px; margin-top: 6px; }
.feature .dsc { font-size: 15px; color: var(--text); margin-top: 4px; }
.feature.f1 { background: var(--teal-bg); }   .feature.f1 .ttl { color: var(--teal); }
.feature.f2 { background: var(--violet-bg); } .feature.f2 .ttl { color: var(--violet); }
.feature.f3 { background: var(--coral-bg); }  .feature.f3 .ttl { color: var(--coral); }

/* badges and article chips */
.badges { direction: rtl; display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.badge { font-size: 13px; font-weight: 700; padding: 4px 12px; border-radius: 999px; }
.badge.legal { background: var(--amber-bg); color: var(--amber); }
.badge.chat { background: var(--blue-bg); color: var(--blue); }
.badge.oos { background: var(--coral-bg); color: var(--coral); }
.badge.retry { background: var(--violet-bg); color: var(--violet); }
.chips { direction: rtl; display: flex; gap: 8px; flex-wrap: wrap; margin: 10px 0 4px; }
.chip { font-size: 13px; font-weight: 600; padding: 4px 11px; border-radius: 8px; background: var(--blue-bg); color: var(--blue); }

.pause { direction: rtl; text-align: right; padding: 12px 16px; border-radius: 12px; margin-bottom: 10px;
  border: 1px solid var(--gold); background: var(--amber-bg); color: var(--amber); font-weight: 700; }
.trace { direction: ltr; text-align: left; border-left: 2px solid var(--gold); margin: 6px 0 6px 8px; padding-left: 14px; }
.step { display: flex; gap: 10px; padding: 6px 0; font-size: 14px; color: var(--text); }
.step .ico { width: 24px; }
.step b { color: var(--accent); margin-right: 4px; }
.step .rest { unicode-bidi: plaintext; color: var(--muted); }
.foot { direction: rtl; text-align: center; color: var(--muted); font-size: 13px; margin-top: 18px; }

/* live journey: one card per graph step */
.journey { direction: rtl; display: flex; flex-wrap: wrap; align-items: stretch; gap: 6px; margin: 4px 0 12px; }
.station { min-width: 104px; padding: 8px 12px; border-radius: 14px; border: 2px solid var(--line); background: var(--bg);
  text-align: center; animation: pop .35s ease-out; }
.station .s-ico { font-size: 22px; }
.station .s-name { font-size: 13px; font-weight: 800; color: var(--text); }
.station .s-det { font-size: 12px; color: var(--muted); unicode-bidi: plaintext; }
.station.ok { border-color: var(--teal); background: var(--teal-bg); }
.station.bad { border-color: var(--coral); background: var(--coral-bg); }
.station.retry { border-color: var(--violet); background: var(--violet-bg); }
.station.pause { border-color: var(--gold); background: var(--amber-bg); margin: 0; animation: pulse 1.6s infinite; text-align: center; }
.station.working { border-style: dashed; animation: pulse 1.2s infinite; }
.arrow { align-self: center; color: var(--gold); font-size: 20px; font-weight: 800; }
@keyframes pop { from { opacity: 0; transform: translateY(6px) scale(.96); } to { opacity: 1; transform: none; } }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .65; } }

/* side-by-side comparison */
.vs-head { direction: rtl; text-align: right; font-weight: 800; font-size: 17px; padding: 6px 12px; border-radius: 10px; margin-bottom: 6px; }
.vs-head.mizan { background: var(--teal-bg); color: var(--teal); }
.vs-head.base { background: var(--bg); color: var(--muted); border: 1px solid var(--line); }
.warn { direction: rtl; text-align: right; padding: 10px 14px; border-radius: 12px; margin: 6px 0 10px; font-weight: 700;
  border: 1px solid var(--coral); background: var(--coral-bg); color: var(--coral); }

/* "scan to try" QR code in the sidebar */
.qr-box { direction: rtl; text-align: center; padding: 12px; border-radius: 18px; background: var(--qr); margin: 6px 0 4px; }
.qr-box .qr-title { font-weight: 800; color: var(--amber); margin-bottom: 8px; }
.qr-box .qr-img { display: inline-block; padding: 6px; background: #fff; border-radius: 12px; line-height: 0; }
.qr-box .qr-img svg { width: 170px; height: 170px; }

/* quick questions in the main area: only on phones, where the sidebar is hidden */
.st-key-phone_samples { display: none; }

@media (max-width: 800px) {
  .features { display: none; }
  .hero { padding: 18px; gap: 10px; }
  .hero .brand { font-size: 30px; }
  .hero .tag { font-size: 15px; }
  .scale3d { flex-basis: 84px; }
  .scale3d svg { width: 84px; }
  .st-key-phone_samples { display: flex; }
  .station { min-width: 86px; padding: 6px 8px; }
}
@media (prefers-reduced-motion: reduce) {
  .scale3d *, .scale3d svg, .station { animation: none !important; }
  .feature, .stButton > button { transition: none; }
}
"""

# Pillar and base first, then the beam with its two pans. Colours are shaded per face, so it reads as metal.
SCALE = (
    '<div class="scale3d" aria-hidden="true"><svg viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg">'
    '<ellipse cx="100" cy="180" rx="62" ry="7" fill="#000" opacity=".18"/>'
    '<path d="M62 176 L74 160 H126 L138 176 Z" style="fill:var(--metal)"/><path d="M100 160 H126 L138 176 H100 Z" style="fill:var(--metal-lo)"/>'
    '<rect x="94" y="40" width="6" height="122" style="fill:var(--metal-hi)"/><rect x="100" y="40" width="6" height="122" style="fill:var(--metal-lo)"/>'
    '<g class="beam"><rect x="26" y="37" width="148" height="5" rx="2" style="fill:var(--metal-hi)"/><rect x="26" y="42" width="148" height="4" rx="2" style="fill:var(--metal-lo)"/>'
    + "".join(
        f'<g class="pan {side}"><path d="M{x} 42 L{x - 24} 104 M{x} 42 L{x + 24} 104" style="stroke:var(--metal)" stroke-width="2" fill="none"/>'
        f'<path d="M{x - 28} 104 A28 22 0 0 0 {x + 28} 104 Z" fill="{low}"/>'
        f'<ellipse cx="{x}" cy="104" rx="28" ry="6" fill="{top}"/></g>'
        for side, x, top, low in (("l", 30, "#5FE0CC", "#0E9F8E"), ("r", 170, "#FF9C85", "#E4573D"))
    )
    + '</g><circle cx="100" cy="38" r="10" style="fill:var(--metal)"/><circle cx="97" cy="35" r="4" fill="#FFFFFF" opacity=".55"/></svg></div>'
)


LOOKS = {"light": "☀️ فاتح", "dark": "🌙 داكن"}


def css(look="light"):
    palette = {"light": LIGHT, "dark": DARK}.get(look, LIGHT)
    variables = "".join(f"--{name}: {value}; " for name, value in palette.items())
    return f"<style>{BASE}\n:root {{ {variables} }}</style>"
