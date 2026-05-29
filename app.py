#!/usr/bin/env python3
"""
Streamlit UI — Multi-Agent Code Review System
Run: streamlit run app.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

import streamlit as st

# ── Page config (must come first) ─────────────────────────────────────────────
st.set_page_config(
    page_title="Code Review System",
    page_icon="🔍",
    layout="centered",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }

/* Page top padding */
.block-container { padding-top: 2.5rem !important; max-width: 860px; }

/* ── Severity badges ── */
.sev {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 99px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}
.sev-CRITICAL, .sev-HIGH { background: #fee2e2; color: #b91c1c; }
.sev-MEDIUM               { background: #fef9c3; color: #854d0e; }
.sev-LOW                  { background: #dbeafe; color: #1e40af; }
.sev-INFO                 { background: #f1f5f9; color: #475569; }

/* ── Finding row ── */
.finding {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 14px;
    border-left: 3px solid #e2e8f0;
    border-radius: 0 8px 8px 0;
    background: #fafafa;
    margin: 6px 0;
    font-size: 0.88rem;
}
.finding.CRITICAL,.finding.HIGH   { border-color: #ef4444; background: #fff5f5; }
.finding.MEDIUM                   { border-color: #f59e0b; background: #fffbeb; }
.finding.LOW                      { border-color: #3b82f6; background: #eff6ff; }
.finding.INFO                     { border-color: #94a3b8; }
.finding-body { flex: 1; }
.finding-loc  { font-size: 0.75rem; color: #94a3b8; font-family: monospace; margin-bottom: 2px; }
.finding-desc { color: #1e293b; margin-bottom: 4px; }
.finding-fix  { color: #15803d; font-size: 0.82rem; }
.finding-fix::before { content: "↳ "; font-weight: 600; }

/* ── Score bar ── */
.score-label { font-size: 0.8rem; font-weight: 600; color: #475569; margin-bottom: 4px; }
.score-row   { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.score-track { flex: 1; height: 8px; background: #e2e8f0; border-radius: 99px; overflow: hidden; }
.score-fill  { height: 100%; border-radius: 99px; }
.fill-5 { background: linear-gradient(90deg,#22c55e,#16a34a); }
.fill-4 { background: linear-gradient(90deg,#86efac,#22c55e); }
.fill-3 { background: linear-gradient(90deg,#fbbf24,#f59e0b); }
.fill-2 { background: linear-gradient(90deg,#fb923c,#f97316); }
.fill-1 { background: linear-gradient(90deg,#f87171,#ef4444); }
.score-val { font-size: 1.1rem; font-weight: 700; color: #0f172a; white-space: nowrap; }

/* ── Info / verdict boxes ── */
.box {
    border-radius: 10px;
    padding: 14px 18px;
    margin: 8px 0;
    font-size: 0.9rem;
    line-height: 1.55;
}
.box-blue  { background: #eff6ff; border: 1px solid #bfdbfe; color: #1e3a8a; }
.box-green { background: #f0fdf4; border: 1px solid #bbf7d0; color: #14532d; }
.box-yellow{ background: #fffbeb; border: 1px solid #fde68a; color: #78350f; }
</style>
""", unsafe_allow_html=True)


# ── Helper: render one finding ─────────────────────────────────────────────────
SEV_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}

def render_findings(findings):
    if not findings:
        st.markdown("_No issues found._")
        return
    for f in sorted(findings, key=lambda x: SEV_ORDER.get(x.severity, 9)):
        extra = f.extra.get("vulnerability_type") or f.extra.get("category") or ""
        tag = f"&nbsp;<small style='color:#94a3b8'>[{extra}]</small>" if extra else ""
        st.markdown(f"""
<div class="finding {f.severity}">
  <div style="padding-top:1px"><span class="sev sev-{f.severity}">{f.severity}</span></div>
  <div class="finding-body">
    <div class="finding-loc">{f.location}{tag}</div>
    <div class="finding-desc">{f.description}</div>
    <div class="finding-fix">{f.suggestion}</div>
  </div>
</div>""", unsafe_allow_html=True)


def score_bar(label, score):
    pct = score / 5 * 100
    st.markdown(f"""
<div class="score-label">{label}</div>
<div class="score-row">
  <div class="score-track"><div class="score-fill fill-{score}" style="width:{pct}%"></div></div>
  <div class="score-val">{score}<span style="font-size:.8rem;color:#94a3b8;font-weight:400"> / 5</span></div>
</div>""", unsafe_allow_html=True)


def count_badge(n, color="#64748b"):
    noun = "issue" if n == 1 else "issues"
    return f'<span style="background:#f1f5f9;color:{color};font-size:.75rem;font-weight:700;padding:2px 10px;border-radius:99px">{n} {noun}</span>'


# ═══════════════════════════════════════════════════════════════════════════════
#  HEADER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<h1 style='font-size:1.9rem;font-weight:700;letter-spacing:-0.02em;margin-bottom:4px'>"
    "Multi-Agent Code Review</h1>"
    "<p style='color:#64748b;font-size:0.95rem;margin-top:0;margin-bottom:28px'>"
    "Bug detection · Security analysis · Style review · Critic scoring"
    "</p>",
    unsafe_allow_html=True,
)

# ═══════════════════════════════════════════════════════════════════════════════
#  INPUT
# ═══════════════════════════════════════════════════════════════════════════════
tab_paste, tab_file = st.tabs(["📋  Paste code", "📁  Upload file"])

code_input = ""

with tab_paste:
    code_input = st.text_area(
        "code",
        height=260,
        placeholder="# Paste any Python, JavaScript, Java, C++… code here",
        label_visibility="collapsed",
    )

with tab_file:
    uploaded = st.file_uploader(
        "file",
        type=["py", "js", "ts", "java", "cpp", "c", "go", "rb", "php", "cs", "rs", "kt", "swift"],
        label_visibility="collapsed",
    )
    if uploaded:
        code_input = uploaded.read().decode("utf-8", errors="replace")
        st.code(code_input[:600] + ("…" if len(code_input) > 600 else ""), language="python")

st.markdown("")  # spacing

run = st.button("🚀  Analyze Code", type="primary", use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════════
#  PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════
if run:
    code = code_input.strip()
    if not code:
        st.warning("Paste some code or upload a file first.")
        st.stop()

    from agents import BugAgent, SecurityAgent, StyleAgent, CriticAgent
    from models import ReviewResult
    from logger import save_run

    result = None

    with st.status("Running review pipeline…", expanded=True) as status:
        try:
            st.write("🔍 Bug Detection Agent…")
            bug = BugAgent().analyze(code=code, code_source="paste")
            st.write(f"   ✅ {len(bug.findings)} finding(s)")

            st.write("🔒 Security Analysis Agent…")
            sec = SecurityAgent().analyze(code=code, bug_output=bug)
            st.write(f"   ✅ {len(sec.findings)} finding(s)")

            st.write("✏️ Style & Quality Agent…")
            sty = StyleAgent().analyze(code=code, bug_output=bug, security_output=sec)
            st.write(f"   ✅ {len(sty.findings)} finding(s)")

            st.write("⚖️ Critic Agent…")
            crit = CriticAgent().evaluate(code=code, bug_output=bug,
                                          security_output=sec, style_output=sty)
            st.write("   ✅ Done")

            result = ReviewResult(code=code, code_source="paste",
                                  bug_output=bug, security_output=sec,
                                  style_output=sty, critic_output=crit)
            status.update(label="Review complete ✓", state="complete")

        except Exception as e:
            status.update(label="Error", state="error")
            st.error(str(e))
            st.stop()

    trace = save_run(result)

    # ═══════════════════════════════════════════════════════════════════════════
    #  RESULTS
    # ═══════════════════════════════════════════════════════════════════════════
    st.divider()
    st.markdown("### Results")

    # ── Agent 1: Bugs ──────────────────────────────────────────────────────────
    c1, c2 = st.columns([6, 1])
    c1.markdown("**🔍 Bug Detection Agent**")
    c2.markdown(count_badge(len(result.bug_output.findings)), unsafe_allow_html=True)
    with st.expander("View findings", expanded=len(result.bug_output.findings) > 0):
        st.caption(result.bug_output.summary)
        render_findings(result.bug_output.findings)

    st.markdown("")

    # ── Agent 2: Security ─────────────────────────────────────────────────────
    c1, c2 = st.columns([6, 1])
    c1.markdown("**🔒 Security Analysis Agent**")
    c2.markdown(count_badge(len(result.security_output.findings)), unsafe_allow_html=True)
    with st.expander("View findings", expanded=len(result.security_output.findings) > 0):
        st.caption(result.security_output.summary)
        render_findings(result.security_output.findings)

    st.markdown("")

    # ── Agent 3: Style ────────────────────────────────────────────────────────
    c1, c2 = st.columns([6, 1])
    c1.markdown("**✏️ Style & Quality Agent**")
    c2.markdown(count_badge(len(result.style_output.findings)), unsafe_allow_html=True)
    with st.expander("View findings", expanded=len(result.style_output.findings) > 0):
        st.caption(result.style_output.summary)
        render_findings(result.style_output.findings)

    st.markdown("")

    # ── Agent 4: Critic ───────────────────────────────────────────────────────
    st.markdown("**⚖️ Critic / Checker Agent**")
    with st.expander("View quality assessment", expanded=True):
        col_a, col_b = st.columns(2)
        dims = result.critic_output.dimensions
        with col_a:
            if dims:
                d = dims[0]
                score_bar(d.name, d.score)
                st.caption(d.justification)
        with col_b:
            if len(dims) > 1:
                d = dims[1]
                score_bar(d.name, d.score)
                st.caption(d.justification)

        if result.critic_output.weak_claims:
            st.markdown("**Weak / unsupported claims**")
            for c in result.critic_output.weak_claims:
                st.markdown(f"- {c}")

        st.markdown(
            f'<div class="box box-blue"><strong>Verdict</strong><br>{result.critic_output.verdict}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="box box-green"><strong>Recommendation</strong><br>{result.critic_output.final_recommendation}</div>',
            unsafe_allow_html=True,
        )

    # ── Summary ───────────────────────────────────────────────────────────────
    st.divider()
    st.markdown("### 📊 Summary")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Bug findings",      len(result.bug_output.findings))
    m2.metric("Security findings", len(result.security_output.findings))
    m3.metric("Style findings",    len(result.style_output.findings))
    m4.metric("Overall score",     f"{result.critic_output.overall_score} / 5")

    st.caption(f"Run trace saved → `{trace.name}`")
