![AutoHeal-API](docs/banner.png)

# AutoHeal-API

Payment webhooks arrive messy, and target APIs change without warning. AutoHeal-API maps a webhook to the API contract, repairs field renames from the error response, and never lets an LLM change a value while repairing.

```mermaid
graph LR
  A[Webhook] --> M[Mapper agent] --> G{Integrity guardrail}
  G -->|pass| X[API tool]
  G -->|fail| V[Verifier / dead-letter queue]
  X -->|200, 401 or attempt cap| V
  X -->|422| D[Debugger agent]
  X -->|429| B[Backoff] --> X
  D -->|renames applied| X
  D -->|no fix| V
```

## How it works

![Payload Mapping](docs/gallery/01-payload-mapping.png)

![Self-Healing](docs/gallery/02-self-healing-drift.png)

![Safe Recovery](docs/gallery/03-safe-recovery.png)

## Design and guardrails
- LangGraph state machine; two LLM agents with Pydantic structured outputs.
- Mapped customer, amount and currency are checked against the raw input in code.
- The debugger may only rename fields.
- LLM retries, optional fallback model, then offline rules (shown in the trace).
- Attempt cap, 429 backoff, no retry on 401, failures stored in SQLite.

## Limits
The target API is a built-in mock. State lives in memory per run. Supports USD, INR, EUR and GBP. The input check is pattern-based, not proof of correctness.

## Run
    pip install -r requirements.txt
    cp .env.example .env   # add GROQ_API_KEY
    uvicorn main:app --reload   # http://localhost:8000
    python test_scenarios.py

## Credits and disclosure
LangGraph, LangChain (langchain-groq), FastAPI, Uvicorn, Pydantic, python-dotenv, React, Babel, Tailwind CSS. LLMs: gpt-oss-120b and gpt-oss-20b on Groq. Code drafted with AI assistants (Claude and others).

## Deploy on Render
New > Blueprint, pick this repo, set `GROQ_API_KEY`.
