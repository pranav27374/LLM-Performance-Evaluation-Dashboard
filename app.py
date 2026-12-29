"""Local-first Streamlit dashboard for comparing LLM benchmark runs."""
from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

ROOT = Path(__file__).parent
DB = Path(os.getenv("LLM_EVAL_DATABASE_PATH", ROOT / "data/llm_eval.sqlite3"))
DATASET = ROOT / "data/benchmark_prompts.jsonl"


def load_cases():
    with DATASET.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def init_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY, run_id TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            case_id TEXT, category TEXT, model TEXT, prompt TEXT, response TEXT,
            status TEXT, error TEXT, latency_ms REAL, prompt_tokens INTEGER,
            completion_tokens INTEGER, keyword_recall REAL, estimated_cost_usd REAL)""")


def estimate_tokens(text):
    return max(1, (len(text) + 3) // 4) if text else 0


def call_model(base_url, api_key, model, case, temperature, max_tokens, timeout):
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key.strip():
        headers["Authorization"] = f"Bearer {api_key.strip()}"
    payload = {"model": model, "messages": [
        {"role": "system", "content": case.get("system_prompt", "Answer accurately.")},
        {"role": "user", "content": case["prompt"]}],
        "temperature": temperature, "max_tokens": max_tokens}
    started = time.perf_counter()
    response = requests.post(url, headers=headers, json=payload, timeout=timeout)
    elapsed = (time.perf_counter() - started) * 1000
    response.raise_for_status()
    body = response.json()
    answer = body["choices"][0]["message"]["content"]
    usage = body.get("usage") or {}
    input_tokens = int(usage.get("prompt_tokens", estimate_tokens(case["prompt"])))
    output_tokens = int(usage.get("completion_tokens", estimate_tokens(answer)))
    expected = [x.casefold() for x in case.get("expected_keywords", [])]
    found = sum(x in answer.casefold() for x in expected)
    recall = found / len(expected) if expected else None
    return answer, elapsed, input_tokens, output_tokens, recall


def run(models, cases, base_url, api_key, temperature, max_tokens, timeout,
        input_rate, output_rate, progress):
    rows = []
    total = len(models) * len(cases)
    done = 0
    run_id = str(int(time.time() * 1000))
    for model in models:
        for case in cases:
            row = {"run_id": run_id, "case_id": case["id"], "category": case["category"],
                   "model": model, "prompt": case["prompt"], "response": "",
                   "status": "success", "error": "", "latency_ms": None,
                   "prompt_tokens": 0, "completion_tokens": 0,
                   "keyword_recall": None, "estimated_cost_usd": None}
            try:
                answer, latency, inp, out, recall = call_model(
                    base_url, api_key, model, case, temperature, max_tokens, timeout)
                row.update(response=answer, latency_ms=latency, prompt_tokens=inp,
                           completion_tokens=out, keyword_recall=recall)
                if input_rate is not None and output_rate is not None:
                    row["estimated_cost_usd"] = (inp * input_rate + out * output_rate) / 1_000_000
            except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
                row.update(status="error", error=f"{type(exc).__name__}: {str(exc)[:300]}")
            rows.append(row)
            done += 1
            progress.progress(done / total, text=f"{done}/{total}: {model} · {case['id']}")
    with sqlite3.connect(DB) as con:
        pd.DataFrame(rows).to_sql("results", con, if_exists="append", index=False)
    return rows


st.set_page_config(page_title="LLM Performance & Evaluation Dashboard", page_icon="📊", layout="wide")
init_db()
st.title("LLM Performance & Evaluation Dashboard")
st.caption("Run the same prompts against different models and compare measurable trade-offs.")

with st.sidebar:
    st.subheader("Workspace")
    st.caption("Local SQLite storage · API keys are not persisted")
    show_demo = st.toggle("Show illustrative demo data", value=True)

with sqlite3.connect(DB) as con:
    history = pd.read_sql_query("SELECT * FROM results ORDER BY id DESC", con)
cases = load_cases()
tabs = st.tabs(["Overview", "Run benchmark", "Run history", "Methodology"])

with tabs[0]:
    display = history.copy()
    if show_demo and display.empty:
        display = pd.DataFrame([
            {"model": "demo-model-a", "latency_ms": 820, "keyword_recall": .75,
             "prompt_tokens": 110, "completion_tokens": 85, "status": "success",
             "estimated_cost_usd": None},
            {"model": "demo-model-b", "latency_ms": 610, "keyword_recall": .67,
             "prompt_tokens": 108, "completion_tokens": 92, "status": "success",
             "estimated_cost_usd": None}])
        st.info("Illustrative demo values only — not live model measurements.")
    if display.empty:
        st.info("Run a benchmark to populate the dashboard.")
    else:
        good = display[display.status == "success"]
        a, b, c, d = st.columns(4)
        a.metric("Successful responses", len(good))
        b.metric("Average latency", f"{good.latency_ms.mean():,.0f} ms" if not good.empty else "—")
        recall = good.keyword_recall.dropna()
        c.metric("Mean keyword recall", f"{recall.mean():.1%}" if not recall.empty else "—")
        cost = good.estimated_cost_usd.dropna()
        d.metric("Estimated cost", f"${cost.sum():.5f}" if not cost.empty else "Not configured")
        if not good.empty and "model" in good:
            summary = good.groupby("model", as_index=False).agg(
                latency_ms=("latency_ms", "mean"), keyword_recall=("keyword_recall", "mean"))
            left, right = st.columns(2)
            left.plotly_chart(px.bar(summary, x="model", y="latency_ms",
                                     title="Average latency (ms)"), use_container_width=True)
            right.plotly_chart(px.bar(summary, x="model", y="keyword_recall",
                                      title="Keyword recall", range_y=[0, 1]), use_container_width=True)
        st.download_button("Export results CSV", display.to_csv(index=False),
                           "llm_benchmark_results.csv", "text/csv")

with tabs[1]:
    st.write("Use an OpenAI-compatible chat-completions endpoint.")
    with st.form("run_form"):
        base_url = st.text_input("API base URL", "https://api.openai.com/v1")
        api_key = st.text_input("API key (session only)", type="password")
        model_text = st.text_area("Model IDs (one per line)", "gpt-4o-mini")
        categories = sorted({case["category"] for case in cases})
        selected = st.multiselect("Prompt categories", categories, default=categories)
        temperature = st.slider("Temperature", 0.0, 1.0, 0.0, 0.1)
        max_tokens = st.number_input("Maximum completion tokens", 32, 8192, 512, 32)
        timeout = st.number_input("Request timeout (seconds)", 5, 300, 60)
        input_rate = st.number_input("Input price per 1M tokens (USD; optional)", min_value=0.0, value=0.0)
        output_rate = st.number_input("Output price per 1M tokens (USD; optional)", min_value=0.0, value=0.0)
        submitted = st.form_submit_button("Run evaluation", type="primary")
    if submitted:
        models = [x.strip() for x in model_text.replace(",", "\n").splitlines() if x.strip()]
        chosen = [case for case in cases if case["category"] in selected]
        if not models or not chosen:
            st.error("Enter at least one model and select at least one category.")
        else:
            bar = st.progress(0)
            rows = run(models, chosen, base_url, api_key, temperature, int(max_tokens),
                       int(timeout), input_rate or None, output_rate or None, bar)
            st.success(f"Saved {len(rows)} benchmark results to local SQLite.")
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

with tabs[2]:
    if history.empty:
        st.info("No saved benchmark runs yet.")
    else:
        st.dataframe(history, use_container_width=True)
        st.download_button("Download history CSV", history.to_csv(index=False),
                           "llm_benchmark_history.csv", "text/csv")

with tabs[3]:
    st.markdown("""
    - **Latency:** elapsed time around the provider request; affected by network and provider load.
    - **Tokens:** provider-reported usage, or a rough character-based estimate when absent.
    - **Estimated cost:** token counts multiplied by rates you enter; not an invoice.
    - **Keyword recall:** expected terms found divided by expected terms; not semantic correctness.
    - **Status:** request success or provider error; HTTP success does not guarantee answer quality.

    Compare models with identical prompts, settings, and endpoint conditions. For rigorous evaluation,
    add human-reviewed labels, task-specific rubrics, and repeated trials. The app is local-first and
    single-user; it does not include authentication or team workspaces.
    """)
