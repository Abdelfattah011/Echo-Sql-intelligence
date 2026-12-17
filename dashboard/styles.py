"""Shared Liquid Glass design system for all ECHO dashboard pages.

One CSS source of truth + a celestial background (stars / meteors / aurora).
Every page does:
    from styles import get_shared_css, inject_celestial
    st.markdown(get_shared_css(), unsafe_allow_html=True)
    inject_celestial()
"""
import random
import streamlit as st


def get_shared_css() -> str:
    return """
<style>
/* ============================================================================
   ECHO — Liquid Glass Design System
   Old ECHO look (dark #0a0e16, brand #8b9bff, cyan #4fd1c5) + glass morphism
   + celestial background + motion effects on the sidebar.
   ============================================================================ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --bg:      #0a0e16;
    --bg2:     #0f1521;
    --panel:   #121927;
    --line:    #1f2a3f;
    --line2:   #2b3a57;
    --text:    #e8ecf6;
    --dim:     #97a3bd;
    --brand:   #8b9bff;
    --cy:      #4fd1c5;
    --ok:      #3ddc97;
    --warn:    #f5b041;
    --bad:     #ff6b81;
    --info:    #4fd1c5;

    /* liquid glass */
    --glass-bg:     rgba(15, 21, 33, 0.55);
    --glass-border: rgba(255, 255, 255, 0.09);
    --glass-blur:   18px;

    --r: 14px;
    --rs: 10px;
    --shadow: 0 8px 24px -14px rgba(0, 0, 0, 0.7);
    --shadow-glass: 0 12px 32px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06);
}

/* ---------------- base -------------------------------------------------- */
html, body, .stApp {
    font-family: Inter, system-ui, sans-serif;
    color: var(--text);
}
.stApp {
    background: radial-gradient(circle at 8% 0%, rgba(139, 155, 255, 0.07), transparent 32%), var(--bg);
}
header[data-testid=stHeader] { background: transparent; }
footer { visibility: hidden; }
[data-testid=stAppDeployButton], .stDeployButton { display: none !important; }
.block-container { max-width: 1360px; padding: 2.4rem 3rem 4rem; }
@media (max-width: 900px) { .block-container { padding: 1.2rem 1rem 3rem; } }

.mono { font-family: 'JetBrains Mono', ui-monospace, monospace; }
.dim { color: var(--dim); font-size: 12px; }
hr { border-color: var(--line); margin: 1.4rem 0; }

::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: #243049; border-radius: 6px; }
::-webkit-scrollbar-thumb:hover { background: var(--brand); }

/* readable Streamlit text everywhere */
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid=stWidgetLabel] *, [data-testid=stExpander] summary { color: var(--text); }
[data-testid=stCaptionContainer], [data-testid=stCaptionContainer] * { color: var(--dim) !important; }

/* ---------------- celestial background --------------------------------- */
#stars, #meteors, .aurora-orb { position: fixed; inset: 0; pointer-events: none; z-index: 0; }
.stApp .main, .stApp [data-testid=stSidebar] { position: relative; z-index: 1; }

.star { position: absolute; border-radius: 50%; background: #fff;
       animation: twinkle var(--d, 3s) ease-in-out infinite; }
@keyframes twinkle { 0%, 100% { opacity: .25; transform: scale(1); }
                     50%      { opacity: .9;  transform: scale(1.25); } }

.meteor {
    position: absolute; top: -120px;
    width: 2px; height: 110px;
    background: linear-gradient(to bottom, transparent, var(--cy), transparent);
    transform: rotate(-35deg);
    animation: meteor-fall var(--md, 11s) linear infinite;
    opacity: 0;
    filter: drop-shadow(0 0 6px rgba(79, 209, 197, 0.8));
}
@keyframes meteor-fall {
    0%   { transform: translate(0, 0) rotate(-35deg);      opacity: 0; }
    4%   { opacity: .8; }
    22%  { transform: translate(-42vw, 88vh) rotate(-35deg); opacity: 0; }
    100% { transform: translate(-42vw, 88vh) rotate(-35deg); opacity: 0; }
}

.aurora-orb {
    width: 44vw; height: 44vw; border-radius: 50%;
    filter: blur(110px); opacity: .14;
    animation: aurora-drift 26s ease-in-out infinite alternate;
}
.aurora-orb.o1 { top: -12vw; left: -10vw;  background: radial-gradient(circle, var(--brand), transparent 70%); }
.aurora-orb.o2 { bottom: -14vw; right: -12vw; background: radial-gradient(circle, var(--cy), transparent 70%);
                 animation-delay: -9s; }
@keyframes aurora-drift {
    from { transform: translate(0, 0) scale(1); }
    to   { transform: translate(6vw, -4vw) scale(1.25); }
}

/* ---------------- glass panels ----------------------------------------- */
.panel {
    position: relative; overflow: hidden;
    background: var(--glass-bg);
    backdrop-filter: blur(var(--glass-blur));
    -webkit-backdrop-filter: blur(var(--glass-blur));
    border: 1px solid var(--glass-border);
    border-radius: var(--r);
    padding: 20px 22px; margin: 8px 0 16px;
    box-shadow: var(--shadow-glass);
    transition: border-color .25s ease, transform .25s ease, box-shadow .25s ease;
}
.panel:hover { border-color: var(--line2); transform: translateY(-1px); }
.panel::after { content: ""; position: absolute; inset: 0 0 auto 0; height: 2px;
                background: var(--c, var(--brand)); opacity: .5; }

/* tone helpers: t-* for app.py, badge--* for the pages */
.t-ok   { --c: var(--ok); }
.t-info { --c: var(--cy); }
.t-warn { --c: var(--warn); }
.t-bad  { --c: var(--bad); }
.t-idle { --c: #5c6786; }

/* KPI cards — both naming styles (.l/.v/.s and __label/__value/__sub) */
.kpi {
    background: var(--glass-bg);
    backdrop-filter: blur(calc(var(--glass-blur) / 2));
    border: 1px solid var(--glass-border);
    border-left: 3px solid var(--c, var(--brand));
    border-radius: var(--r);
    padding: 16px 18px;
    box-shadow: var(--shadow);
    transition: transform .2s ease, box-shadow .2s ease;
}
.kpi:hover { transform: translateY(-2px); box-shadow: var(--shadow-glass); }
.kpi .l, .kpi__label { font-size: 12px; color: var(--dim); font-weight: 600; text-transform: uppercase; letter-spacing: .5px; }
.kpi .v, .kpi__value { font-size: 28px; font-weight: 800; letter-spacing: -.5px; margin: 4px 0; color: var(--text); }
.kpi .s, .kpi__sub { font: 500 11.5px 'JetBrains Mono', monospace; color: var(--c, var(--dim)); }

/* badge — both .badge.t-* and .badge--* */
.badge {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 5px 12px; border-radius: 99px;
    border: 1px solid var(--c, var(--cy));
    color: var(--c, var(--cy));
    background: color-mix(in srgb, var(--c, var(--cy)) 10%, transparent);
    font: 600 11.5px 'JetBrains Mono', monospace; letter-spacing: .7px;
}
.badge.live::before { content: ""; width: 7px; height: 7px; border-radius: 50%;
                      background: var(--c, var(--cy)); animation: pulse 1.8s ease-in-out infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
.badge--ok    { color: var(--ok);  border-color: var(--ok);  background: rgba(61, 220, 151, 0.08); }
.badge--warn  { color: var(--warn);border-color: var(--warn);background: rgba(245, 176, 65, 0.08); }
.badge--bad   { color: var(--bad); border-color: var(--bad); background: rgba(255, 107, 129, 0.08); }
.badge--info,
.badge--echo  { color: var(--cy);  border-color: var(--cy);  background: rgba(79, 209, 197, 0.08); }
.badge--shout { color: var(--brand); border-color: var(--brand); background: rgba(139, 155, 255, 0.08); }

/* ---------------- typography blocks ------------------------------------ */
.caption { font: 500 10.5px 'JetBrains Mono', monospace; color: var(--dim);
           letter-spacing: 1.2px; text-transform: uppercase; }
.eyebrow {
    display: inline-block; padding: 4px 11px;
    border: 1px solid rgba(139, 155, 255, 0.35);
    border-radius: 99px; background: rgba(139, 155, 255, 0.08);
    color: var(--brand); font: 600 11px 'JetBrains Mono', monospace; letter-spacing: 2px;
}
.hero { font-size: clamp(34px, 4.4vw, 52px); font-weight: 800; line-height: 1.08;
        letter-spacing: -1.6px; margin: 14px 0 12px; }
.hero b { color: var(--brand); }
.lead { color: var(--dim); font-size: 15px; line-height: 1.75; max-width: 68ch; }
.sec { font-size: 19px; font-weight: 700; letter-spacing: -.3px; margin: 36px 0 4px; }
.sub { color: var(--dim); font-size: 13px; margin-bottom: 14px; }

/* ---------------- sidebar: glass + motion ------------------------------- */
[data-testid=stSidebar] {
    background: rgba(11, 16, 26, 0.82) !important;
    backdrop-filter: blur(22px) !important;
    -webkit-backdrop-filter: blur(22px) !important;
    border-right: 1px solid var(--line);
}
[data-testid=stSidebarContent] { padding: 1.5rem 1.1rem; }

/* Streamlit's multipage navigation (the page list in the sidebar) */
[data-testid=stSidebarNav] ul { list-style: none; padding: 0; margin: 0.5rem 0 1rem; }
[data-testid=stSidebarNav] li {
    position: relative;
    margin: 4px 6px; padding: 11px 14px;
    border: 1px solid transparent;
    border-radius: var(--rs);
    font: 500 13.5px Inter, sans-serif;
    transition: transform .28s cubic-bezier(.22, 1.2, .36, 1),
                background .2s ease, border-color .2s ease, box-shadow .25s ease;
}
[data-testid=stSidebarNav] li a {
    color: #cfd6e6; text-decoration: none; display: block;
    transition: color .2s ease;
}
[data-testid=stSidebarNav] li:hover {
    transform: translateX(8px) scale(1.02);
    background: rgba(139, 155, 255, 0.08);
    border-color: var(--line2);
    box-shadow: 0 6px 18px -8px rgba(139, 155, 255, 0.5);
}
[data-testid=stSidebarNav] li a:hover { color: var(--text); }
[data-testid=stSidebarNav] li a[aria-current=page] { color: var(--brand); font-weight: 700; }
[data-testid=stSidebarNav] li a[aria-current=page]::before {
    content: ""; position: absolute; left: 0; top: 20%; bottom: 20%;
    width: 3px; border-radius: 3px; background: var(--brand);
    box-shadow: 0 0 10px var(--brand);
}

/* brand */
.brand { display: flex; align-items: center; gap: 10px; font-size: 26px; font-weight: 800;
         letter-spacing: -.6px; color: var(--text); }
.brand span, .brand-mark { color: var(--brand); }

/* static nav rows (system modules etc.) */
.nav {
    display: flex; align-items: center; gap: 11px;
    padding: 10px 12px; margin-bottom: 6px;
    border: 1px solid var(--line); border-radius: var(--rs);
    background: rgba(255, 255, 255, 0.02);
    font: 500 11.5px 'JetBrains Mono', monospace; color: #cfd6e6;
    transition: border-color .2s, background .2s, transform .25s cubic-bezier(.22, 1.2, .36, 1);
}
.nav:hover {
    border-color: var(--line2); background: rgba(139, 155, 255, 0.06);
    transform: translateX(6px);
}
.nav i, .nav-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--cy); flex-shrink: 0; }

/* ---------------- pipeline stepper ---------------------------------------- */
.stages { display: grid; grid-template-columns: repeat(6, 1fr); gap: 0; margin: 10px 0 4px; }
.stage { position: relative; padding: 30px 10px 4px 0; font-size: 13px; }
.stage::before { content: ""; position: absolute; left: 0; top: 8px;
                 width: 11px; height: 11px; border-radius: 50%; background: var(--c, var(--dim)); }
.stage::after { content: ""; position: absolute; left: 20px; right: 10px; top: 13px;
               height: 1px; background: var(--line2); }
.stage:last-child::after { display: none; }
.stage b { display: block; color: var(--text); }
.stage i { font: 500 11px 'JetBrains Mono', monospace; color: var(--c, var(--dim)); font-style: normal; }
@media (max-width: 800px) { .stages { grid-template-columns: 1fr 1fr; } }

/* ---------------- proof / comparison ------------------------------------ */
.cmp { display: grid; grid-template-columns: 1fr auto 1fr; gap: 12px; align-items: center; margin-top: 10px; }
.cmp .n { font-size: 26px; font-weight: 800; letter-spacing: -.4px; }
.cmp .arrow { color: var(--dim); font-size: 20px; }
.delta {
    display: inline-block; margin-top: 12px; padding: 3px 10px; border-radius: 8px;
    background: rgba(79, 209, 197, 0.12); color: var(--cy);
    font: 600 12px 'JetBrains Mono', monospace;
}

/* diff view */
.diff { background: #080b13; border: 1px solid var(--line); border-radius: 12px;
       padding: 12px 0; overflow-x: auto; font: 12.5px/1.65 'JetBrains Mono', monospace; white-space: pre; }
.diff div { padding: 0 16px; }
.diff .a { background: rgba(61, 220, 151, 0.12); color: #9bf3cf; }
.diff .d { background: rgba(255, 107, 129, 0.12); color: #ffb0bd; }
.diff .h { color: var(--dim); }

/* ---------------- findings ------------------------------------------------ */
.bug, .finding {
    border: 1px solid color-mix(in srgb, var(--c, var(--brand)) 40%, transparent);
    border-left: 3px solid var(--c, var(--brand));
    border-radius: 12px; padding: 14px 16px; margin: 9px 0;
    background: color-mix(in srgb, var(--c, var(--brand)) 5%, transparent);
}
.bug b { font-size: 15px; }
.bug p, .finding__desc { color: #cdd3e4; font-size: 13px; line-height: 1.7; margin: 7px 0 0; }
.explain h4 { margin: 16px 0 4px; font-size: 12px; color: var(--dim); font-weight: 600; letter-spacing: .3px; }
.explain p { font-size: 15px; line-height: 1.8; margin: 0; max-width: 78ch; color: var(--text); }

/* ---------------- step trace cards ---------------------------------------- */
.trace-card {
    background: var(--glass-bg);
    backdrop-filter: blur(12px);
    border: 1px solid var(--line); border-radius: var(--r);
    padding: 16px; min-height: 160px; margin-bottom: 14px;
    transition: border-color .2s, transform .2s ease;
}
.trace-card:hover { border-color: var(--brand); transform: translateY(-2px); }
.trace-card.ok { border-color: #1f4a3a; }
.trace-card.failed { border-color: var(--bad); background: rgba(36, 19, 32, 0.85); }
.tc-top { display: flex; justify-content: space-between;
          font: 600 11px 'JetBrains Mono', monospace; color: var(--dim); margin-bottom: 8px; }
.tc-title { font-size: 15px; font-weight: 700; margin-bottom: 12px; word-break: break-all; }
.tc-rows { font-size: 26px; font-weight: 800; }
.tc-err { color: var(--bad); font-size: 11.5px; margin-top: 9px; }

/* scoreboard rows (page: 1_Scoreboard) */
.srow { display: grid; grid-template-columns: 210px 1fr 190px; gap: 16px; align-items: center;
       padding: 11px 0; border-bottom: 1px solid var(--line); }
.srow:last-child { border-bottom: none; }
.sname { font-weight: 600; font-size: 13.5px; }
.sbar { height: 8px; border-radius: 99px; background: var(--line); overflow: hidden; }
.sbar i { display: block; height: 100%; border-radius: 99px; background: var(--cy);
          transition: width .3s ease; box-shadow: 0 0 8px rgba(79, 209, 197, 0.5); }
.sbar i.suspect { background: var(--warn); box-shadow: 0 0 8px rgba(245, 176, 65, 0.5); }
.sval { font: 500 12.5px 'JetBrains Mono', monospace; color: var(--dim); text-align: right; }
.sval b { color: var(--text); font-weight: 600; }
.shead { display: grid; grid-template-columns: 210px 1fr 190px; gap: 16px; padding-bottom: 8px;
        border-bottom: 1px solid var(--line);
        font: 600 10.5px 'JetBrains Mono', monospace; color: var(--dim);
        letter-spacing: 1.2px; text-transform: uppercase; }
.shead span:last-child { text-align: right; }
@media (max-width: 900px) {
    .srow, .shead { grid-template-columns: 1fr; }
    .sval, .shead span:last-child { text-align: left; }
}

/* ---------------- inputs / buttons / tabs -------------------------------- */
div[data-testid=stTextArea] textarea {
    background: rgba(8, 11, 19, 0.85) !important; color: #d4e0ff !important;
    border: 1px solid var(--line2) !important; border-radius: 12px !important;
    padding: 16px !important;
    font-family: 'JetBrains Mono', monospace !important; font-size: 13.5px !important;
    line-height: 1.7 !important;
}
div[data-testid=stTextArea] textarea:focus {
    border-color: var(--brand) !important;
    box-shadow: 0 0 0 3px rgba(139, 155, 255, 0.16) !important;
}
div[data-testid=stTextInput] input {
    background: rgba(8, 11, 19, 0.85) !important; color: #d4e0ff !important;
    border: 1px solid var(--line2) !important; border-radius: var(--rs) !important;
    font-family: 'JetBrains Mono', monospace !important; font-size: 13px !important;
}
.stButton > button {
    border-radius: var(--rs) !important; min-height: 48px !important;
    font-weight: 600 !important; transition: filter .2s, border-color .2s, transform .2s !important;
}
.stButton > button[kind=primary] {
    background: linear-gradient(135deg, #6f7df0, #3aa7b8) !important;
    border: 1px solid var(--brand) !important; color: #fff !important;
    box-shadow: 0 6px 16px -8px rgba(111, 125, 240, 0.7) !important;
}
.stButton > button[kind=primary]:hover { filter: brightness(1.12) !important; transform: translateY(-1px); }
.stButton > button[kind=secondary] {
    background: rgba(255, 255, 255, 0.03) !important;
    border: 1px solid var(--line2) !important; color: var(--text) !important;
}
.stTabs [data-baseweb=tab] { font-weight: 600; color: var(--dim); }
.stTabs [aria-selected=true] { color: var(--text); }

/* altair / dataframes */
.stAltairChart { border: 1px solid var(--line); border-radius: var(--r); background: rgba(8, 11, 19, 0.5); }
.stDataFrame { border: 1px solid var(--line); border-radius: var(--r); }

/* force our font on all Streamlit internals */
.stMarkdown, .stMarkdown p, .stMarkdown li,
[data-testid=stWidgetLabel], [data-testid=stCaptionContainer],
.stSelectbox label, .stMultiSelect label,
.stNumberInput label, .stTextInput label,
.stTextArea label, .stCheckbox label {
    font-family: Inter, system-ui, sans-serif !important;
    color: inherit !important;
}

/* reduced motion */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }
}
</style>
"""


def inject_celestial() -> None:
    """Render the fixed celestial layer: 60 twinkling stars, 4 meteors, 2 aurora orbs.

    Deterministic (seeded) so the sky does not reshuffle on every Streamlit rerun.
    """
    rnd = random.Random(20261217)
    parts = ['<div id="stars">']
    for _ in range(60):
        top = rnd.randint(0, 100)
        left = rnd.randint(0, 100)
        size = rnd.choice([1, 1, 2, 2, 2, 3])
        dur = round(rnd.uniform(2.2, 5.5), 1)
        delay = round(rnd.uniform(0, 4), 1)
        parts.append(
            f'<div class="star" style="top:{top}%; left:{left}%; width:{size}px; height:{size}px;'
            f'--d:{dur}s; animation-delay:{delay}s"></div>'
        )
    parts.append("</div>")
    parts.append('<div id="meteors">')
    for i in range(4):
        left = rnd.randint(20, 85)
        dur = round(rnd.uniform(9, 16), 1)
        delay = round(i * 4 + rnd.uniform(0, 2), 1)
        parts.append(
            f'<div class="meteor" style="left:{left}%; --md:{dur}s; animation-delay:{delay}s"></div>'
        )
    parts.append("</div>")
    parts.append('<div class="aurora-orb o1"></div><div class="aurora-orb o2"></div>')
    st.markdown("\n".join(parts), unsafe_allow_html=True)
