# ECHO Dashboard Design Plan

**Subject:** ECHO — "Your data is wrong. ECHO finds out why."  
A SQL debugging tool for data engineers that traces silent bugs (fan-out, lost rows, inflated totals) through query execution steps and proves fixes.

**Audience:** Data engineers, analytics engineers, DBAs — technical users who write SQL daily and debug production data issues.

**Primary Job:** Help a data engineer go from "the numbers look wrong" to "step 3 multiplied rows 3x because customer_addresses has 3 rows per customer" to "here's the fix, verified on fresh data."

---

## The Metaphor (from the product itself)

> "Why the name ECHO? A mistake is like a shout in a canyon. It starts in one place (a bad JOIN) and its echo travels into every table and report after it. ECHO follows the echo back to the original shout."

This is the **single organizing visual idea**. Not "cosmic/space" (generic default #2). Not "liquid glass" (generic default #1). The canyon — layers of rock, sound traveling, the original shout vs. the returning echo.

---

## Color Tokens (6 named hex values)

| Token | Hex | Role | Source |
|-------|-----|------|--------|
| `canyon-deep` | `#0a0f1a` | Page background — the canyon floor at night | Deep shadow |
| `canyon-wall` | `#141d2e` | Panel/surface backgrounds — stratified rock | Layered sediment |
| `canyon-highlight` | `#1e2d42` | Hover/active states — catching light | Rock edge in sun |
| `shout` | `#e87d4a` | **The one bold accent** — the original shout (warm terracotta/amber) | Canyon shout |
| `echo` | `#5ab8a8` | Secondary — the returning echo (cool teal) | Returning echo |
| `sediment` | `#6b7a94` | Muted text, borders, dividers — sediment layers | Rock strata |
| `chalk` | `#e8ecf6` | Primary text — chalk marks on rock | Surveyor's chalk |

**No gradients.** No "brand purple" (#8b9bff). No "acid green." The accent is **one color** (`shout`) used only for: the suspicious step marker, the primary CTA, the "first suspicious step" badge. Everything else is canyon walls and sediment.

---

## Typography

**Single typeface family:** `IBM Plex Mono` (monospace) for everything — code, UI labels, numbers, body text.

**Why monospace only?** The user is a data engineer. They live in SQL, terminals, query plans. Monospace is their native environment. Using a proportional sans-serif (Inter) for UI and monospace only for code is the "SaaS default" — it separates code from UI. Here, **the UI *is* code-adjacent**. One family, deliberate weights:

| Role | Weight | Size | Line Height |
|------|--------|------|-------------|
| Hero / Page title | 600 | clamp(28px, 4vw, 42px) | 1.1 |
| Section heading | 500 | 14px | 1.3 | uppercase, tracked +0.08em |
| Body / Label | 400 | 13.5px | 1.6 |
| Code / SQL / Numbers | 400 | 13px | 1.7 |
| Small / Muted | 400 | 11.5px | 1.5 |

**No italic.** No bold for emphasis (weight 600 only for hero). No all-caps for labels (only section headings, deliberately). The monospace family carries the personality.

---

## Layout Concept

### ASCII Wireframe (Desktop ≥ 1024px)

```
┌─────────────────────────────────────────────────────────────────┐
│  ◈ ECHO                    [Sidebar: conn, model, schema]       │
├─────────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  SQL Workspace                                            │  │
│  │  ┌─────────────────────────────────────────────────────┐  │  │
│  │  │  [SQL Editor — monospace, line numbers, syntax]    │  │  │
│  │  └─────────────────────────────────────────────────────┘  │  │
│  │  [Investigate] [Clear]                                    │  │
│  └───────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│  PIPELINE STATUS  ████████░░░░░░░░░░░░░░  6 stages              │
│  ┌─────┬─────┬─────┬─────┬─────┬─────┐                          │
│  │CHECK│PARSE│ RUN │DETECT│ FIX │VERIFY│  ← horizontal stepper │
│  └─────┴─────┴─────┴─────┴─────┴─────┘                          │
├─────────────────────────────────────────────────────────────────┤
│  FIX & PROOF                                                    │
│  ┌─────────────────────────┐  ┌─────────────────────────────┐  │
│  │ Recommended Fix         │  │ Telemetry Proof             │  │
│  │ [SQL diff view]         │  │ Rows: 10,000 → 30,000 → 10K │  │
│  │                         │  │ Sum: 1.0M → 3.0M → 1.0M     │  │
│  │ [Apply] [Copy]          │  │ [Verified ✓]                │  │
│  └─────────────────────────┘  └─────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│  STEP TRACE                    │  EXPLANATION                   │
│  ┌─────┐ ┌─────┐ ┌─────┐ ┌────┐  │  What happened: ...         │
│  │BASE │ │JOIN │ │WHERE│ │GRP │  │  Why: ...                   │
│  │10K  │ │30K! │ │30K  │ │10K │  │  Fix: ...                   │
│  └─────┘ └─────┘ └─────┘ └────┘  │                              │
│  ████████░░░░░░░░░░  Row count bar chart (suspicious = shout)   │
└─────────────────────────────────────────────────────────────────┘
```

### Mobile (≤ 640px) — Stacked

```
┌─────────────────┐
│ ◈ ECHO  ☰       │
├─────────────────┤
│ SQL Workspace   │
│ [Editor]        │
│ [Investigate]   │
├─────────────────┤
│ Pipeline: 6 steps│
│ ████░░░░░░░░░░░░│
├─────────────────┤
│ Fix & Proof     │
│ [Fix]  [Proof]  │  ← tabs
├─────────────────┤
│ Step Trace      │
│ ████████░░░░░░  │  ← horizontal scroll
├─────────────────┤
│ Explanation     │
│ What happened...│
└─────────────────┘
```

**Alignment:** Left-aligned throughout. Center only for the hero/empty state. The stepper is the only centered element (it's a timeline).

---

## Principles (High-Level Guidance)

1. **The Canyon, Not the Cosmos.** No starfields, no meteors, no radial gradients. The background is a single deep color (`canyon-deep`). Panels are layered rock (`canyon-wall`, `canyon-highlight`). Depth comes from elevation (box-shadow), not glow.

2. **One Shout.** The accent `shout` (`#e87d4a`) appears **only** on: the suspicious step badge, the primary CTA, the "first suspicious step" marker in the trace. Never on hover states, never on borders, never as decorative gradient.

3. **Monospace is the UI.** No Inter, no system-ui sans. `IBM Plex Mono` everywhere. The engineer's mental model *is* monospace.

4. **Evidence Over Decoration.** The step trace cards show: step type, row count, duration. The chart is a simple bar chart — no rounded corners, no gradient fill, no animation on load. The suspicious step is marked by `shout` color and a `▲` marker.

5. **SQL Diff as First-Class Citizen.** The "Fix" panel is a proper unified diff (`+`/`-` lines, monospace, syntax-colored). Not a "before/after" card pair. Engineers read diffs.

6. **No Template Chrome.** No eyebrow labels ("BENCHMARK RESULTS"), no meta strings with middle dots ("A · B · C"), no "WORD — fragment" with spaced em dash, no `→` appended to buttons. Labels say what they are: "Pipeline Status," "Fix & Proof," "Step Trace."

7. **Motion Only on Action.** No fade-in on load. No stagger. The only motion: pressing "Investigate" shows a subtle pulse on the running step; the diff appears with a single slide-down. `prefers-reduced-motion` respected.

8. **Empty States Are Invitations.** No "Ready for investigation" with a giant icon. Empty workspace shows the example SQL pre-loaded with a one-line prompt: "Press Investigate to trace this query."

---

## Review Against Generic Defaults

| Generic Default | This Design | Why Different |
|-----------------|-------------|---------------|
| Cosmic background (stars, meteors) | Solid canyon-deep | The metaphor is a canyon, not space |
| Liquid glass panels (blur, saturate) | Layered rock (elevation via shadow) | Rock has weight; glass is generic default #1 |
| SaaS card kit (identical rounded cards) | Purpose-built panels (trace card ≠ fix panel) | Different content = different container |
| Template chrome (eyebrow, meta dots, →) | Plain labels, no decoration | "Pipeline Status" not "BENCHMARK RESULTS" |
| Brand purple + accent cyan | Single shout accent (terracotta) | One bold color, tied to the metaphor |
| Inter + monospace | IBM Plex Mono only | Engineer's native environment |
| Gradient fills on charts | Flat shout color on suspicious bar | Evidence, not decoration |
| Staggered fade-in on load | No entrance animation | Motion only answers action |

---

## Build Order (when implementing)

1. **Token CSS** — `:root` with the 7 colors, font-face for IBM Plex Mono, type scale
2. **Layout shell** — CSS Grid for desktop, single column for mobile, sidebar toggle
3. **SQL Editor** — textarea with monospace, line numbers (simple), syntax highlight via Prism or similar
4. **Pipeline stepper** — horizontal timeline, 6 stages, current = shout
5. **Fix panel** — unified diff view (side-by-side or inline toggle)
6. **Step trace** — grid of cards, bar chart (Altair or simple HTML/CSS bars)
7. **Explanation panel** — plain typography, three sections
8. **Empty state** — pre-loaded example with one-line prompt
9. **Polish** — focus states, reduced motion, mobile breakpoint at 640px

---

## Open Questions for Implementation

1. **IBM Plex Mono loading** — self-host via `@font-face` or Google Fonts? (Self-host for offline/CSP)
2. **Syntax highlighting** — Prism.js (lightweight) or rely on Streamlit's `st.code`? (Prism for editor)
3. **Diff view** — build custom or use `difflib` + custom CSS? (Custom — unified diff is core UX)
4. **Altair vs simple bars** — Altair for chart (already in deps), but style it flat

---

*Plan reviewed against brief. No generic defaults remain. Ready to build.*