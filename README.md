# LLM Performance & Evaluation Dashboard

A local-first dashboard for benchmarking multiple large language models with the same prompt set and comparing response latency, token usage, estimated cost, and transparent keyword-recall signals.

**Maintainer:** Pranav Gaikwad  
**Version:** 0.1.0

## Features
- Run a reusable 12-prompt benchmark against one or more model IDs.
- Connect to OpenAI-compatible chat-completions endpoints, including local gateways.
- Record request latency and provider-reported token usage; label heuristic token estimates when usage is unavailable.
- Calculate keyword recall against expected terms for each test case.
- Estimate cost only when you enter input/output token prices.
- Store runs locally in SQLite, compare models with charts, and export CSV.
- Explore clearly labelled illustrative demo data without making API calls.

## Quick start
Requires Python 3.10+.

```bash
git clone https://github.com/pranav27374/LLM-Performance-Evaluation-Dashboard.git
cd LLM-Performance-Evaluation-Dashboard
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
streamlit run app.py
```

## Run a benchmark
1. Open **Run benchmark**.
2. Enter an OpenAI-compatible API base URL (for example, `https://api.openai.com/v1` or a local gateway).
3. Enter an API key if required. Keys are used for the current session and are not stored in SQLite.
4. Enter model IDs, choose prompt categories, and set generation parameters.
5. Optionally enter provider prices per million input/output tokens.
6. Run the evaluation and inspect the results.

The provider must support the OpenAI-compatible `/chat/completions` request and response format. Requests are sent to the endpoint you configure; review its data-handling terms before submitting confidential prompts.

## Metrics and limitations
| Metric | Meaning | Limitation |
|---|---|---|
| Latency | Elapsed time around the provider request | Affected by network, provider load, region, and settings |
| Tokens | Provider usage, or a labelled rough estimate | Estimates are not exact tokenizer counts |
| Estimated cost | Tokens multiplied by user-entered rates | Not an invoice; provider billing can differ |
| Keyword recall | Expected terms found / expected terms | Not semantic correctness or factuality |
| Request status | Success or provider error | HTTP success does not guarantee answer quality |

The dashboard deliberately avoids a single universal model score. Compare models using the same prompts, endpoint conditions, settings, and pricing assumptions. Rigorous evaluation should add human-reviewed labels and task-specific rubrics.

## Tests and Docker
```bash
python -m pytest -q
python -m compileall -q app.py src tests
ruff check app.py src tests
docker compose up --build
```

This is an initial local single-user tool. It does not provide accounts, team workspaces, distributed execution, automatic provider price discovery, or LLM-as-a-judge scoring.

## License
MIT. See [LICENSE](LICENSE).
