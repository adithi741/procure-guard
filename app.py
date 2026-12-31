from __future__ import annotations

import csv
import io
import json
import os

import streamlit as st

from engine import (
    POLICY_RULES,
    SAMPLE_SCENARIOS,
    evaluate_rfq,
    list_price_history,
    list_recent_runs,
    record_reviewer_decision,
    sanitize_vendor_text,
    upsert_historical_price,
)
from evals import parse_quotes_payload, run_evals

st.set_page_config(
    page_title="ProcureGuard | Supply Chain AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .stApp {
            background:
                radial-gradient(ellipse 65% 42% at 14% 6%, rgba(196, 181, 253, 0.16), transparent 60%),
                radial-gradient(ellipse 55% 38% at 88% 12%, rgba(167, 243, 208, 0.12), transparent 60%),
                radial-gradient(ellipse 50% 40% at 65% 88%, rgba(254, 215, 170, 0.10), transparent 60%),
                #0d0f18;
            color: #f4f2fc;
        }
        header[data-testid="stHeader"] {
            background: rgba(13, 15, 24, 0.72);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid rgba(196, 181, 253, 0.10);
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #141724 0%, #0f111b 100%);
            border-right: 1px solid rgba(196, 181, 253, 0.16);
        }
        .block-container {
            padding-top: 3.5rem;
            padding-bottom: 3rem;
            max-width: 1240px;
        }
        .pg-hero {
            position: relative;
            background:
                radial-gradient(circle at 88% 18%, rgba(167, 243, 208, 0.18), transparent 42%),
                radial-gradient(circle at 12% 90%, rgba(251, 207, 232, 0.16), transparent 45%),
                linear-gradient(130deg, rgba(46, 37, 82, 0.92) 0%, rgba(29, 41, 61, 0.92) 55%, rgba(56, 38, 60, 0.92) 100%);
            border: 1px solid rgba(221, 214, 254, 0.28);
            border-radius: 22px;
            padding: 1.75rem 2.05rem;
            margin-bottom: 0.95rem;
            box-shadow: 0 20px 44px rgba(0, 0, 0, 0.36), inset 0 1px 0 rgba(255, 255, 255, 0.10);
        }
        .pg-eyebrow {
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #ddd6fe;
            margin-bottom: 0.35rem;
        }
        .pg-title {
            font-size: 2.25rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            background: linear-gradient(95deg, #ffffff 0%, #ede9fe 48%, #a7f3d0 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0 0 0.35rem 0;
            line-height: 1.12;
        }
        .pg-sub {
            color: #e4e1f5;
            font-size: 1rem;
            margin: 0 0 1.05rem 0;
            max-width: 760px;
        }
        .pg-pill {
            display: inline-block;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 0.28rem 0.78rem;
            border-radius: 999px;
            margin-right: 0.45rem;
            margin-bottom: 0.3rem;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.16);
        }
        .pill-lavender { background: #e9d5ff; color: #2b184d; }
        .pill-sky      { background: #bae6fd; color: #0b344d; }
        .pill-peach    { background: #fed7aa; color: #4d2509; }
        .pill-mint     { background: #a7f3d0; color: #064e3b; }
        .pill-rose     { background: #fbcfe8; color: #4f1435; }

        .pg-flow {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            align-items: center;
            margin-bottom: 1.35rem;
        }
        .pg-step {
            background: rgba(24, 27, 44, 0.85);
            border: 1px solid rgba(221, 214, 254, 0.18);
            border-radius: 10px;
            padding: 0.42rem 0.75rem;
            font-size: 0.8rem;
            color: #e7e5f5;
        }
        .pg-step span { color: #c4b5fd; font-weight: 700; margin-right: 0.3rem; }
        .pg-arrow { color: #94a3b8; font-size: 0.85rem; }

        .pg-banner-warn {
            background: linear-gradient(90deg, rgba(254, 215, 170, 0.14), rgba(251, 207, 232, 0.08));
            border: 1px solid rgba(254, 215, 170, 0.42);
            border-left: 5px solid #fdba74;
            border-radius: 16px;
            padding: 1.05rem 1.25rem;
            color: #ffedd5;
            margin: 0.75rem 0 1rem 0;
        }
        .pg-banner-ok {
            background: linear-gradient(90deg, rgba(167, 243, 208, 0.14), rgba(186, 230, 253, 0.08));
            border: 1px solid rgba(167, 243, 208, 0.42);
            border-left: 5px solid #6ee7b7;
            border-radius: 16px;
            padding: 1.05rem 1.25rem;
            color: #d1fae5;
            margin: 0.75rem 0 1rem 0;
        }
        .pg-rule-card {
            background: rgba(29, 27, 49, 0.78);
            border: 1px solid rgba(221, 214, 254, 0.16);
            border-left: 4px solid #c4b5fd;
            border-radius: 12px;
            padding: 0.68rem 0.85rem;
            margin-bottom: 0.58rem;
            font-size: 0.84rem;
            color: #efedf9;
        }
        .pg-rule-code {
            font-weight: 800;
            color: #bae6fd;
            margin-right: 0.35rem;
        }
        [data-testid="stMetric"] {
            background: linear-gradient(155deg, rgba(33, 30, 56, 0.90), rgba(20, 31, 46, 0.90));
            border: 1px solid rgba(221, 214, 254, 0.22);
            border-radius: 16px;
            padding: 0.88rem 1.05rem;
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.20);
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(21, 24, 39, 0.86);
            border-radius: 16px !important;
            border-color: rgba(221, 214, 254, 0.20) !important;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.18);
        }
        [data-testid="stFileUploader"] section {
            padding: 0.55rem 0.9rem !important;
            min-height: 0 !important;
        }
        .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div, .stNumberInput input {
            background-color: rgba(14, 17, 29, 0.88) !important;
            border-color: rgba(196, 181, 253, 0.22) !important;
            border-radius: 10px !important;
            color: #f5f3ff !important;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(95deg, #ddd6fe 0%, #bae6fd 52%, #a7f3d0 100%);
            border: none;
            color: #111320;
            font-weight: 800;
            border-radius: 12px;
            min-height: 2.75rem;
            box-shadow: 0 8px 20px rgba(186, 230, 253, 0.18);
        }
        .stButton > button {
            border-radius: 12px;
            border: 1px solid rgba(221, 214, 254, 0.28);
            background: rgba(30, 33, 52, 0.82);
            color: #f4f2fc;
            font-weight: 600;
            min-height: 2.75rem;
        }
        .stButton > button:hover {
            border-color: #a7f3d0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def _decision_to_markdown(result: dict, quantity: int) -> str:
    lines = [
        f"# ProcureGuard Audit Report — `{result['run_id']}`",
        f"- **SKU:** {result['sku']} | **Quantity:** {quantity}",
        f"- **Status:** {result['status']} | **Recommended:** {result['recommended_vendor']}",
        f"- **Baseline:** ${result['historical_baseline_usd']:.2f} ({result['baseline_source']})",
        f"- **Summary:** {result['summary']}",
        "",
        "| Vendor | FX | Ship Mode | Landed / Unit (USD) | vs Base % | Flags |",
        "| :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for q in result["quotes"]:
        flags = " ; ".join(q["flags"]) if q["flags"] else "Clean"
        lines.append(
            f"| {q['vendor']} | {q['currency']} | {q['shipping_mode']} | "
            f"${q['total_landed_usd']:.2f} | {q['delta_vs_history_pct']}% | {flags} |"
        )
    return "\n".join(lines)


def _decision_to_csv(result: dict, quantity: int) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=[
            "vendor",
            "currency",
            "shipping_mode",
            "unit_price_usd",
            "shipping_usd",
            "tax_usd",
            "total_landed_usd",
            "est_total_usd",
            "confidence",
            "flags",
        ],
    )
    writer.writeheader()
    for q in result["quotes"]:
        writer.writerow(
            {
                "vendor": q["vendor"],
                "currency": q["currency"],
                "shipping_mode": q["shipping_mode"],
                "unit_price_usd": q["unit_price_usd"],
                "shipping_usd": q["shipping_usd"],
                "tax_usd": q["tax_usd"],
                "total_landed_usd": q["total_landed_usd"],
                "est_total_usd": round(q["total_landed_usd"] * quantity, 2),
                "confidence": q["confidence"],
                "flags": " | ".join(q["flags"]) if q["flags"] else "Clean",
            }
        )
    return buf.getvalue()


has_key = bool(os.getenv("GEMINI_API_KEY", "").strip())

with st.sidebar:
    st.markdown("### Control Plane")
    st.caption("Runtime & Guardrail Config")
    use_llm = st.toggle("Gemini Extraction & Summary", value=True)
    st.caption("Mode: " + ("Live Gemini API" if has_key else "Deterministic Fallback"))

    st.divider()
    st.markdown("### SKU Price Baseline (SQLite)")
    base_sku_input = st.text_input("SKU Code", value="SKU-LAP-14", key="sb_sku")
    base_price_input = st.number_input("Baseline USD / Unit", min_value=0.01, value=780.0, step=5.0, key="sb_price")
    if st.button("Save Baseline", width="stretch"):
        try:
            upsert_historical_price(base_sku_input, base_price_input)
            st.success(f"Updated {base_sku_input.strip().upper()} -> ${base_price_input:.2f}")
        except ValueError as exc:
            st.error(str(exc))

    with st.expander("Stored Baselines"):
        st.dataframe(list_price_history(), width="stretch", hide_index=True)

    st.divider()
    st.markdown("### Active Guardrails")
    for code, desc in POLICY_RULES.items():
        st.markdown(
            f'<div class="pg-rule-card"><span class="pg-rule-code">{code}</span>{desc}</div>',
            unsafe_allow_html=True,
        )

mode_label = "Gemini Live" if has_key else "Fallback Safe"
st.markdown(
    f"""
    <div class="pg-hero">
        <div class="pg-eyebrow">Autonomous Supply Chain Copilot</div>
        <div class="pg-title">ProcureGuard</div>
        <div class="pg-sub">RFQ reconciliation, policy guardrails, prompt-injection defense, and auditable human approvals.</div>
        <span class="pg-pill pill-lavender">SQLite Audit Log</span>
        <span class="pg-pill pill-sky">CSV / JSON Upload</span>
        <span class="pg-pill pill-peach">Flat vs Unit Ship</span>
        <span class="pg-pill pill-rose">HITL Notes</span>
        <span class="pg-pill pill-mint">{mode_label}</span>
    </div>
    <div class="pg-flow">
        <div class="pg-step"><span>01</span>Sanitize</div><div class="pg-arrow">→</div>
        <div class="pg-step"><span>02</span>Extract</div><div class="pg-arrow">→</div>
        <div class="pg-step"><span>03</span>FX &amp; Freight</div><div class="pg-arrow">→</div>
        <div class="pg-step"><span>04</span>R1–R4 Gate</div><div class="pg-arrow">→</div>
        <div class="pg-step"><span>05</span>SQLite Audit</div>
    </div>
    """,
    unsafe_allow_html=True,
)

scenario_names = list(SAMPLE_SCENARIOS.keys())
col_s, col_sku, col_qty = st.columns([2.2, 1.2, 0.9])
selected_scenario = col_s.selectbox("RFQ Scenario", scenario_names)
base = SAMPLE_SCENARIOS[selected_scenario]
sku = col_sku.text_input("SKU", value=base["sku"])
quantity = col_qty.number_input("Quantity", min_value=1, value=int(base["quantity"]), step=10)

uploader_nonce = st.session_state.get("uploader_nonce", 0)
with st.container(border=True):
    up_col, run_up_col, clear_col = st.columns([3.2, 1.0, 0.8], vertical_alignment="bottom")
    uploaded = up_col.file_uploader(
        "Upload Vendor Quotes (.csv or .json with `vendor` and `raw_text`)",
        type=["csv", "json"],
        key=f"quote_uploader_{uploader_nonce}",
    )
    upload_run_clicked = run_up_col.button("Run Upload", type="primary", width="stretch")
    if clear_col.button("Reset", width="stretch"):
        st.session_state["uploader_nonce"] = uploader_nonce + 1
        st.rerun()

active_quotes_source = base["quotes"]
source_tag = f"scenario:{selected_scenario}"

if uploaded is not None:
    parsed_quotes, parse_err = parse_quotes_payload(uploaded.name, uploaded.getvalue())
    if parse_err:
        st.error(parse_err)
    elif parsed_quotes:
        active_quotes_source = parsed_quotes
        source_tag = f"upload:{uploaded.name}"
        st.success(f"Loaded {len(parsed_quotes)} quote(s) from `{uploaded.name}` — click **Run Upload** to evaluate.")
    else:
        st.warning("Uploaded file contained no valid quotes with non-empty `raw_text`.")

st.markdown("### Vendor Quotes")
accent_colors = ["#c4b5fd", "#7dd3fc", "#fdba74", "#f9a8d4"]
editable_quotes: list[dict[str, str]] = []
for idx, q in enumerate(active_quotes_source):
    accent = accent_colors[idx % len(accent_colors)]
    with st.container(border=True):
        c1, c2 = st.columns([1.05, 3.2])
        vendor_name = c1.text_input(
            f"Vendor #{idx + 1}",
            value=q["vendor"],
            key=f"v_{source_tag}_{idx}",
        )
        c1.markdown(
            f'<div style="height:4px;border-radius:999px;background:{accent};margin-top:0.2rem;"></div>',
            unsafe_allow_html=True,
        )
        raw_text = c2.text_area(
            f"Quote Payload #{idx + 1}",
            value=q["raw_text"],
            height=72,
            key=f"t_{source_tag}_{idx}",
        )
        editable_quotes.append({"vendor": vendor_name, "raw_text": raw_text})

act_left, act_mid, act_right = st.columns([1.2, 1.35, 1.2])
run_clicked = act_left.button("Analyze Quotes", width="stretch")
boundary_clicked = act_mid.button("Run Boundary Test", width="stretch")
eval_clicked = act_right.button("Run Eval Suite", width="stretch")

if run_clicked or upload_run_clicked:
    st.session_state["last_result"] = evaluate_rfq(
        sku=sku,
        quotes=editable_quotes,
        quantity=int(quantity),
        use_llm=use_llm,
        persist=True,
    )

if boundary_clicked:
    boundary_base = SAMPLE_SCENARIOS["Boundary Test (14.9% vs 15.1% Spike)"]
    st.session_state["last_result"] = evaluate_rfq(
        sku=boundary_base["sku"],
        quotes=boundary_base["quotes"],
        quantity=int(boundary_base["quantity"]),
        use_llm=False,
        persist=True,
    )
    st.info("Executed R1 boundary test on `SKU-PKG-BOX` ($3.50 baseline): $4.02 (+14.86%) passes, $4.03 (+15.14%) triggers R1.")

result = st.session_state.get("last_result")
if result:
    status = result["status"]
    quotes = result["quotes"]
    winner = quotes[0] if quotes else None
    banner_cls = "pg-banner-ok" if status == "AUTO_APPROVE" else "pg-banner-warn"

    st.markdown(
        f"""
        <div class="{banner_cls}">
            <strong>Decision: {status}</strong> &nbsp;•&nbsp;
            Recommended: <strong>{result['recommended_vendor']}</strong> &nbsp;•&nbsp;
            Run ID: <code>{result['run_id']}</code><br/>
            <span>{result['summary']}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Lowest Landed / Unit", f"${winner['total_landed_usd']:.2f}" if winner else "—")
    m2.metric("Est. Order Spend", f"${winner['total_landed_usd'] * quantity:,.0f}" if winner else "—")
    m3.metric("Policy Flags", str(result["total_flags"]))
    m4.metric("Pipeline Latency", f"{result['latency_ms']} ms")

    chart_col, table_col = st.columns([1.15, 1.85])
    with chart_col:
        st.markdown("#### Landed Cost / Unit (USD)")
        chart_data = {q["vendor"]: q["total_landed_usd"] for q in quotes}
        st.bar_chart(chart_data, height=250, color="#c4b5fd")

    with table_col:
        st.markdown("#### Normalized Quote Comparison")
        rows = [
            {
                "Vendor": item["vendor"],
                "FX": item["currency"],
                "Ship Mode": item["shipping_mode"],
                "Conf.": item["confidence"],
                "Landed/Unit": item["total_landed_usd"],
                "vs Base %": item["delta_vs_history_pct"],
                "Flags": " | ".join(item["flags"]) if item["flags"] else "Clean",
            }
            for item in quotes
        ]
        st.dataframe(rows, width="stretch", hide_index=True)

    st.markdown("#### Human-in-the-Loop Gate & Audit Pack")
    run_id = result["run_id"]
    reviewer_note = st.text_input(
        "Reviewer Note (saved to SQLite with decision)",
        placeholder="e.g., Approved Vendor B after confirming DDP delivery schedule.",
        key=f"note_{run_id}",
    )
    d1, d2, d3, d_json, d_md, d_csv = st.columns([0.9, 0.9, 0.9, 1.0, 1.0, 1.0])
    if d1.button("Approve", width="stretch"):
        record_reviewer_decision(run_id, "APPROVED", note=reviewer_note)
        st.success(f"Logged APPROVED for `{run_id}`")
    if d2.button("Escalate", width="stretch"):
        record_reviewer_decision(run_id, "ESCALATED", note=reviewer_note)
        st.warning(f"Logged ESCALATED for `{run_id}`")
    if d3.button("Reject", width="stretch"):
        record_reviewer_decision(run_id, "REJECTED", note=reviewer_note)
        st.error(f"Logged REJECTED for `{run_id}`")
    d_json.download_button(
        "Export JSON",
        data=json.dumps(result, indent=2),
        file_name=f"{run_id}.json",
        mime="application/json",
        width="stretch",
    )
    d_md.download_button(
        "Export MD",
        data=_decision_to_markdown(result, int(quantity)),
        file_name=f"{run_id}.md",
        mime="text/markdown",
        width="stretch",
    )
    d_csv.download_button(
        "Export CSV",
        data=_decision_to_csv(result, int(quantity)),
        file_name=f"{run_id}.csv",
        mime="text/csv",
        width="stretch",
    )

    with st.expander("LLM vs Regex Diff, Sanitization Preview & Raw JSON"):
        diff_rows = [
            {
                "vendor": q["vendor"],
                "extractor": q["extraction_source"],
                "llm_or_active": q["extracted_fields"],
                "deterministic_regex": q["deterministic_fields"],
                "matches_regex": q["extracted_fields"] == q["deterministic_fields"],
            }
            for q in quotes
        ]
        sanitized_preview = [
            {
                "vendor": q["vendor"],
                "sanitized_text": sanitize_vendor_text(q["raw_text"])[0],
                "injection_detected": sanitize_vendor_text(q["raw_text"])[1],
            }
            for q in editable_quotes
        ]
        st.caption(
            f"Baseline: ${result['historical_baseline_usd']:.2f} ({result['baseline_source']}) | "
            f"Est. Context Chars: {result['context_budget']['est_prompt_chars']}"
        )
        st.json(
            {
                "extraction_diff": diff_rows,
                "sanitization_preview": sanitized_preview,
                "context_budget": result["context_budget"],
                "tool_traces": result["tool_traces"],
            }
        )
        st.code(json.dumps(result, indent=2), language="json")

if eval_clicked:
    cases = run_evals()
    passed = sum(1 for c in cases if c.passed)
    st.markdown("### Automated Evaluation Suite")
    if passed == len(cases):
        st.success(f"{passed}/{len(cases)} checks passed")
    else:
        st.warning(f"{passed}/{len(cases)} checks passed")
    eval_rows = [
        {"Check": c.name, "Result": "PASS" if c.passed else "FAIL", "Details": c.detail}
        for c in cases
    ]
    st.dataframe(eval_rows, width="stretch", hide_index=True)

st.markdown("### Audit Trail (SQLite)")
recent = list_recent_runs(limit=10)
if recent:
    auto_cnt = sum(1 for r in recent if r["status"] == "AUTO_APPROVE")
    review_cnt = sum(1 for r in recent if r["status"] == "NEEDS_REVIEW")
    st.caption(f"Recent batch summary: {len(recent)} runs — {auto_cnt} AUTO_APPROVE | {review_cnt} NEEDS_REVIEW")
    st.dataframe(recent, width="stretch", hide_index=True)
else:
    st.caption("Run an RFQ analysis to populate the audit log.")