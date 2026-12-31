"""Groq primary model, fallback model, then offline rules as a labelled last resort."""
import os
import time
from langchain_groq import ChatGroq


def models():
    return [os.getenv("GROQ_PRIMARY_MODEL", "openai/gpt-oss-120b"),
            os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b")]


def structured(schema, prompt: str, offline):
    if os.getenv("GROQ_API_KEY"):
        for name in models():
            try:
                llm = ChatGroq(model=name, temperature=0, timeout=20, max_retries=1)
                out = llm.with_structured_output(schema, method="function_calling").invoke(prompt)
                if out is not None:
                    return out, name
            except Exception as e:
                print(f"LLM {name} failed: {type(e).__name__}: {e}")
                time.sleep(0.8)
    return offline(), "offline rules (no LLM)"
