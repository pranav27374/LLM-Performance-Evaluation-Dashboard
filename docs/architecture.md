# Architecture

The application is a local-first Streamlit interface.

1. **Benchmark dataset** — newline-delimited JSON cases in `data/benchmark_prompts.jsonl`.
2. **Provider adapter** — sends OpenAI-compatible chat-completions requests to the endpoint configured by the user.
3. **Measurement** — records elapsed request time, provider token usage (or labelled estimates), keyword recall, request status, and optional estimated cost.
4. **Persistence** — stores result rows in a local SQLite database. API keys are not stored.
5. **Presentation** — Streamlit and Plotly display aggregate comparisons, run history, and CSV exports.

The initial implementation is single-user and intended for local use. It does not provide authentication, team workspaces, distributed execution, or a hosted multi-tenant service.
