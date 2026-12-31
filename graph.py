import json
import sqlite3
import time
from typing import Any, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph

from agents.debugger import run_debugger
from agents.mapper import run_mapper
from guardrails.integrity import violations
from schemas.models import TraceStep
from tools.sandbox_api import execute_target_webhook

load_dotenv()


class AgentState(TypedDict, total=False):
    raw_input: str
    fault: str
    max_retries: int
    payload: dict[str, Any]
    status: int
    response: dict[str, Any]
    attempt: int
    repaired: bool
    traces: list
    outcome: str


def step(state, name, status, summary, snapshot=None, ms=0.0):
    t = TraceStep(step_num=len(state["traces"]) + 1, agent_or_tool=name, status=status, latency_ms=ms, summary=summary,
                  payload_snapshot=snapshot)
    return state["traces"] + [t.model_dump()]


def guard(state):
    bad = violations(state["raw_input"], state["payload"])
    return {"status": 0, "attempt": 0, "response": {"violations": bad},
            "traces": step(state, "IntegrityGuardrail", "GUARDRAIL_TRIGGERED" if bad else "SUCCESS",
                           "; ".join(bad) or "Customer, amount and currency match the input")}


def executor(state):
    start = time.perf_counter()
    attempt = state["attempt"] + 1
    status, resp = execute_target_webhook(state["payload"], attempt, state["fault"])
    ms = round((time.perf_counter() - start) * 1000, 1)
    return {"attempt": attempt, "status": status, "response": resp,
            "traces": step(state, f"WebhookExecutorTool (attempt {attempt})",
                           "SUCCESS" if status == 200 else "ERROR",
                           f"HTTP {status}: {json.dumps(resp)}", state["payload"], ms)}


def backoff(state):
    wait = min(state["response"].get("retry_after", 1), 5)
    time.sleep(wait)
    return {"traces": step(state, "RateLimitBackoff", "HEALED", f"Waited {wait}s, no LLM call", ms=wait * 1000)}


def verifier(state):
    ok = state["status"] == 200
    outcome = (f"SETTLED in {state['attempt']} attempt(s)" if ok
               else f"DEAD-LETTERED after {state['attempt']} attempt(s)")
    if not ok:
        with sqlite3.connect("dlq.db") as db:
            db.execute("CREATE TABLE IF NOT EXISTS dlq(ts REAL, input TEXT, reason TEXT)")
            db.execute("INSERT INTO dlq VALUES(?,?,?)",
                       (time.time(), state["raw_input"], json.dumps(state["response"])))
    return {"outcome": outcome,
            "traces": step(state, "Verifier", "SUCCESS" if ok else "GUARDRAIL_TRIGGERED",
                           outcome, state["response"])}


def after_execution(state):
    if state["attempt"] >= state["max_retries"]:
        return "verifier"
    return {422: "debugger", 429: "backoff"}.get(state["status"], "verifier")


def build_graph():
    g = StateGraph(AgentState)
    for name, fn in [("mapper", run_mapper), ("guard", guard), ("executor", executor),
                     ("debugger", run_debugger), ("backoff", backoff), ("verifier", verifier)]:
        g.add_node(name, fn)
    g.add_edge(START, "mapper")
    g.add_edge("mapper", "guard")
    g.add_conditional_edges("guard", lambda s: "verifier" if s["response"]["violations"] else "executor",
                            ["verifier", "executor"])
    g.add_conditional_edges("executor", after_execution, ["debugger", "backoff", "verifier"])
    g.add_conditional_edges("debugger", lambda s: "executor" if s["repaired"] else "verifier",
                            ["executor", "verifier"])
    g.add_edge("backoff", "executor")
    g.add_edge("verifier", END)
    return g.compile()
