![AutoHeal-API](docs/banner.png)

<div align="center">

# AutoHeal-API

### APIs change. Your integration heals itself.

AI repairs the field names. Code makes sure it never touches the money.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agents-1C3C3C)
![Groq](https://img.shields.io/badge/Groq-gpt--oss-F55036)

[Live demo](https://autoheal-api-0i6y.onrender.com/)

</div>

---

## The problem
Payment webhooks arrive messy, and the APIs receiving them change. One renamed field can break an integration until someone fixes it by hand.

## What it does

| | |
|---|---|
| **Understands** | Turns JSON, CSV-like or plain text into a strict payload |
| **Checks** | Code confirms customer, amount and currency against the input |
| **Heals** | Repairs renamed fields from the API's error message |
| **Recovers** | Backs off on rate limits, stops on bad credentials |
| **Shows** | Streams every step, with model and latency |

## Architecture

```mermaid
flowchart LR
  A([Webhook]) --> M[Mapper agent] --> G{Integrity check}
  G -->|pass| X[Payment API tool]
  G -->|fail| V[Verifier]
  X -->|422| D[Debugger agent] -->|renames only| X
  X -->|429| B[Backoff] --> X
  X -->|200, 401 or attempt cap| V
  D -->|no fix| V
  V -->|not settled| Q[(Dead-letter queue)]
```

## How it works

![Payload Mapping](docs/gallery/01-payload-mapping.png)

![Self-Healing](docs/gallery/02-self-healing-drift.png)

![Safe Recovery](docs/gallery/03-safe-recovery.png)

## Live Execution Trace

<!-- Add the original dashboard screenshot as docs/trace.png when available. -->

## Try it in 30 seconds

| Scenario | Expected result |
|---|---|
| Self-healing drift | 422 → healed → settled in 2 attempts |
| Messy legacy text | Settled in 1 attempt |
| Bad credentials | 401 → dead-lettered, no retry |
| Rate limit | 429 → wait → settled in 2 attempts |
| Missing amount | Blocked before reaching the API |

## Guardrails
- Pydantic structured outputs for both agents.
- The debugger can rename fields but cannot change values.
- Primary model, then fallback model, then labelled offline rules.
- Capped attempts, and failed payments are saved to SQLite.

## Run locally

```bash
git clone https://github.com/architasaha21/AutoHeal-API.git
cd AutoHeal-API
pip install -r requirements.txt
cp .env.example .env      # add GROQ_API_KEY
python -m uvicorn main:app --reload
```
Open http://localhost:8000. Offline tests: `python test_scenarios.py`

## Deploy on Render
Choose **New > Blueprint**, pick this repo and set `GROQ_API_KEY`. The free tier sleeps when idle, so the first load can take about a minute.

## Project structure
```
agents/       mapper and debugger
guardrails/   model fallback and integrity check
schemas/      Pydantic contracts
tools/        mock payment API
static/       web UI
graph.py      LangGraph routing
main.py       FastAPI streaming server
```

## Limits
The payment API is a mock, so no money moves. The input check is pattern-based. Supports USD, INR, EUR and GBP.

## Built with
LangGraph, LangChain, FastAPI, Uvicorn, Pydantic, python-dotenv, React, Babel, Tailwind CSS, and gpt-oss models on Groq. Code drafted with AI assistants (Claude and others).
