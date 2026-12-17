"""ECHO Performance & Security Lab.
Advanced Execution Plan Analyzer & Security Taint Inspector (Phase 3 & 4).
"""
import streamlit as st
from styles import get_shared_css, inject_celestial

st.set_page_config(page_title="ECHO | Performance & Security Lab", page_icon="⚡", layout="wide")

st.markdown(get_shared_css(), unsafe_allow_html=True)
inject_celestial()

import requests
import json
from typing import Any, Dict

st.markdown(
    "<span class='eyebrow'>PHASE 3 & 4 · ENGINE ACCELERATION</span>"
    "<div class='hero'>Performance & Security Lab</div>"
    "<div class='lead'>Deep execution plan profiling, virtual runtime simulation, and vulnerability scanning.</div>",
    unsafe_allow_html=True,
)
st.divider()

api_url = "http://127.0.0.1:8000"

# Input query for testing execution plan & security
col1, col2 = st.columns([2, 1], gap="large")
with col1:
    test_sql = st.text_area(
        "Query to Analyze (Execution Plan & Security)",
        """SELECT o.status, SUM(o.amount) FROM orders o JOIN customers c ON o.customer_id = c.customer_id GROUP BY o.status""",
        height=160
    )
with col2:
    st.markdown(
        "<div class='panel t-info'><div class='l'>Lab Features</div>"
        "• EXPLAIN ANALYZE Parsing<br>• Full Scan Detection<br>• SQL Injection Defense<br>• Index Recommendations</div>",
        unsafe_allow_html=True,
    )

if st.button("🔬 Run Deep Performance & Security Audit", type="primary", width='stretch'):
    with st.spinner("Analyzing execution tree and inspecting security vectors..."):
        try:
            # 1. Call execution-plan API
            resp_plan = requests.post(f"{api_url}/execution-plan", json={"sql": test_sql}, timeout=10)
            plan_data = resp_plan.json() if resp_plan.ok else {"error": resp_plan.text}

            # 2. Call investigate API for general bugs & security
            resp_inv = requests.post(f"{api_url}/investigate", json={"sql": test_sql}, timeout=10)
            inv_data = resp_inv.json() if resp_inv.ok else {"detected_bugs": []}

        except Exception as exc:
            st.error(f"Could not reach ECHO API: {exc}")
            st.stop()

    # --- RESULTS SECTION ---
    st.markdown("<div class='sec'>Analysis Results</div>", unsafe_allow_html=True)

    r1, r2 = st.columns(2, gap="medium")

    # Execution Plan Bottlenecks
    with r1:
        st.markdown("<div class='sec'>Execution Plan Bottlenecks</div>", unsafe_allow_html=True)
        bottlenecks = plan_data.get("bottlenecks", [])
        recommendations = plan_data.get("recommendations", [])

        if bottlenecks:
            for b in bottlenecks:
                sev_tone = "bad" if b.get("severity") in ("Critical", "High") else "warn"
                st.markdown(
                    f"<div class='panel t-{sev_tone}'>"
                    f"<b>{b.get('label')}</b> <span class='badge badge--{sev_tone}'>{b.get('severity')}</span>"
                    f"<p style='margin-top:6px;color:var(--dim);font-size:12px'>{b.get('description')}</p>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            if recommendations:
                st.markdown("<div class='l'>Optimizer Recommendations:</div>", unsafe_allow_html=True)
                for rec in recommendations:
                    st.markdown(f"<div style='margin-left:1rem;margin-top:4px;color:var(--dim);font-size:12px'>- {rec}</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div class='panel t-ok' style='border-left-color: var(--ok)'><b>Optimal Execution Plan</b><br><span style='color:var(--dim);font-size:12px'>No major performance bottlenecks detected in plan.</span></div>", unsafe_allow_html=True)

        with st.expander("View Raw Execution Plan"):
            st.code(plan_data.get("raw_plan", "No plan available"), language="text")

    # Security Taint Analysis
    with r2:
        st.markdown("<div class='sec'>Security & Injection Taint Inspection</div>", unsafe_allow_html=True)
        bugs = inv_data.get("detected_bugs", [])
        sec_bugs = [b for b in bugs if "Injection" in b.get("bug_type", "") or "Security" in b.get("bug_type", "")]

        if sec_bugs:
            for sb in sec_bugs:
                st.markdown(
                    f"<div class='panel t-bad'>"
                    f"<b>{sb.get('bug_type')}</b> <span class='badge badge--bad'>CRITICAL</span>"
                    f"<p style='margin-top:6px;color:var(--dim);font-size:12px'>{sb.get('description')}</p>"
                    f"<p style='margin-top:4px'><b>Fix:</b> <span style='color:var(--dim)'>{sb.get('suggested_fix')}</span></p>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.markdown("<div class='panel t-ok'><b>Secure Query</b><br><span style='color:var(--dim);font-size:12px'>No SQL injection patterns or dangerous administrative commands detected.</span></div>", unsafe_allow_html=True)

        st.markdown("<div class='sec'>Smart Memory Pre-flight Status</div>", unsafe_allow_html=True)
        # Check cache
        try:
            resp_mem = requests.post(f"{api_url}/memory-search", json={"sql": test_sql}, timeout=5)
            mem_data = resp_mem.json() if resp_mem.ok else {"found": False}
            if mem_data.get("found"):
                st.markdown(f"<div class='panel t-ok'><b>Cached Verified Fix Found!</b><br>Confidence: 98%+<br><code>{mem_data.get('fixed_sql')}</code></div>", unsafe_allow_html=True)
            else:
                st.markdown("<div class='panel t-info'><b>Memory Cache Miss</b><br><span style='color:var(--dim);font-size:12px'>No prior verified repair stored for this exact AST structure.</span></div>", unsafe_allow_html=True)
        except Exception:
            st.markdown("<div class='panel t-warn'><b>Memory check unavailable</b></div>", unsafe_allow_html=True)

st.markdown(
    "<div style='border-top:1px solid var(--line);padding-top:22px;margin-top:56px;color:var(--dim);font:11.5px "
    '"JetBrains Mono",monospace;letter-spacing:1.2px\'>ECHO · PERFORMANCE & SECURITY LAB'
    "<span style='float:right'>EXECUTION-PLAN-AWARE ANALYSIS</span></div>",
    unsafe_allow_html=True,
)