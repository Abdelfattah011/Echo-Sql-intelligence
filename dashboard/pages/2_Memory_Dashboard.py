"""ECHO Smart Memory Analytics Dashboard.
Runs as a Streamlit page inside the main ECHO app (Liquid Glass Design System).
URL: /Smart Memory Dashboard (from sidebar page_link).
"""
import streamlit as st
from styles import get_shared_css, inject_celestial

st.set_page_config(page_title="ECHO Smart Memory", page_icon="◈", layout="wide")

st.markdown(get_shared_css(), unsafe_allow_html=True)
inject_celestial()

import pandas as pd
from decimal import Decimal
from typing import Any, Dict

try:
    from Engine.memory.smart_memory import memory, HAS_CHROMADB, HAS_TRANSFORMERS
except Exception:
    memory = None
    HAS_CHROMADB = False
    HAS_TRANSFORMERS = False


# =====================================================================
# HELPERS
# =====================================================================
def num(v: Any, empty: str = "N/A") -> str:
    if v is None:
        return empty
    if isinstance(v, (int, float)):
        return f"{int(v):,}" if v == int(v) else f"{v:,.2f}"
    return str(v)


def kpi_card(label: str, value: str, sub: str, tone: str) -> str:
    return (
        f"<div class='kpi t-{tone}'><div class='l'>{label}</div>"
        f"<div class='v'>{value}</div><div class='s'>{sub}</div></div>"
    )


# =====================================================================
# PAGE CONTENT
# =====================================================================

st.markdown(
    "<span class='eyebrow'>SELF-LEARNING SQL ENGINE</span>"
    "<div class='hero'>Smart Memory Analytics</div>"
    "<div class='lead'>Real-time insights from the self-healing fix memory system. "
    "Every verified repair is stored, scored, and ready for instant reuse.</div>",
    unsafe_allow_html=True,
)
st.divider()

# Load stats
stats: Dict[str, Any] = {}
if memory is not None:
    try:
        stats = memory.get_stats()
    except Exception as exc:
        st.error(f"Failed to load Smart Memory stats: {exc}")
else:
    st.error("Smart Memory module not available.")

if not stats:
    st.stop()

# --- Top KPI Cards ---
c1, c2, c3, c4, c5, c6 = st.columns(6, gap="medium")
c1.markdown(kpi_card("Total Patterns", num(stats.get("total_patterns")), "Learned fixes", "info"), unsafe_allow_html=True)
c2.markdown(kpi_card("Total Hits", num(stats.get("total_hits")), "Cache lookups", "info"), unsafe_allow_html=True)
c3.markdown(kpi_card("Successful Fixes", num(stats.get("total_successes")), "Verified repairs", "ok"), unsafe_allow_html=True)
avg_conf = stats.get("avg_confidence") or 0.0
c4.markdown(kpi_card("Avg Confidence", f"{avg_conf:.2%}", "Trust score", "warn"), unsafe_allow_html=True)
max_conf = stats.get("max_confidence") or 0.0
c5.markdown(kpi_card("Max Confidence", f"{max_conf:.2%}", "Highest trust", "ok"), unsafe_allow_html=True)
c6.markdown(kpi_card("Min Confidence", f"{stats.get('min_confidence') or 0:.2%}", "Lowest trust", "bad"), unsafe_allow_html=True)

st.divider()

# --- Dialect Breakdown ---
st.markdown("<div class='sec'>Performance by SQL Dialect</div>", unsafe_allow_html=True)
st.markdown("<div class='sub'>Breakdown of stored patterns by SQL dialect.</div>", unsafe_allow_html=True)

dialects = stats.get("dialect_breakdown", {})
if dialects:
    dialect_df = pd.DataFrame([
        {
            "Dialect": dialect,
            "Patterns": data.get("patterns", 0),
            "Avg Confidence": round(data.get("avg_confidence", 0.0), 3),
            "Successes": data.get("successes", 0),
        }
        for dialect, data in dialects.items()
    ])
    st.dataframe(dialect_df, width='stretch', hide_index=True)
else:
    st.info("No dialect data available.")

st.divider()

# --- Category Breakdown ---
st.markdown("<div class='sec'>Category Breakdown</div>", unsafe_allow_html=True)
st.markdown("<div class='sub'>Fix categories detected by the engine.</div>", unsafe_allow_html=True)

categories = stats.get("category_breakdown", {})
if categories:
    category_df = pd.DataFrame([
        {
            "Category": cat,
            "Patterns": data.get("patterns", 0),
            "Avg Confidence": round(data.get("avg_confidence", 0.0), 3),
            "Successes": data.get("successes", 0),
        }
        for cat, data in categories.items()
    ])
    st.dataframe(category_df, width='stretch', hide_index=True)
else:
    st.info("No category data available.")

st.divider()

# --- Recent Activity ---
st.markdown("<div class='sec'>Recent Activity</div>", unsafe_allow_html=True)
st.markdown("<div class='sub'>Most recent memory entries.</div>", unsafe_allow_html=True)

recent = stats.get("recent_activity", [])
if recent:
    recent_df = pd.DataFrame([
        {
            "Norm SQL": (r.get("norm_sql") or "")[:80] + ("..." if len(r.get("norm_sql") or "") > 80 else ""),
            "Fixed SQL": (r.get("fixed_sql") or "")[:80] + ("..." if len(r.get("fixed_sql") or "") > 80 else ""),
            "Hits": r.get("hits", 0),
            "Successes": r.get("successes", 0),
            "Confidence": f"{r.get('confidence', 0.0):.2%}",
            "Last Used": r.get("last_used", "Recently"),
            "Dialect": r.get("dialect", "duckdb"),
            "Category": r.get("category", "unknown"),
        }
        for r in recent
    ])
    st.dataframe(recent_df, width='stretch', hide_index=True)
else:
    st.info("No recent activity available.")

st.divider()

# --- Capabilities Badges ---
st.markdown("<div class='sec'>System Capabilities</div>", unsafe_allow_html=True)
cap1, cap2 = st.columns(2, gap="medium")
cap1.markdown(
    f"<div class='panel t-info'><div class='l'>Vector Search</div>"
    f"<span class='badge badge--echo'>{'ChromaDB Enabled' if HAS_CHROMADB else 'ChromaDB Disabled'}</span>"
    f"<div style='margin-top:8px;color:var(--dim);font-size:12px'>Semantic similarity search for stored fixes.</div></div>",
    unsafe_allow_html=True,
)
cap2.markdown(
    f"<div class='panel t-info'><div class='l'>Embeddings</div>"
    f"<span class='badge badge--echo'>{'Transformers Active' if HAS_TRANSFORMERS else 'Exact Match Only'}</span>"
    f"<div style='margin-top:8px;color:var(--dim);font-size:12px'>Vector embedding generation for semantic search.</div></div>",
    unsafe_allow_html=True,
)

st.markdown(
    "<div style='border-top:1px solid var(--line);padding-top:22px;margin-top:56px;color:var(--dim);font:11.5px "
    '"JetBrains Mono",monospace;letter-spacing:1.2px\'>ECHO · SMART MEMORY ANALYTICS'
    "<span style='float:right'>SELF-LEARNING SQL ENGINE</span></div>",
    unsafe_allow_html=True,
)