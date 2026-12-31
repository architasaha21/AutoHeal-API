import json
import re
import time

from guardrails.resilience import structured
from schemas.models import Rename, RepairPlan, TraceStep


def _offline(error: dict) -> RepairPlan:
    found = re.findall(r"'(\w+)' was renamed to '(\w+)'", json.dumps(error))
    return RepairPlan(root_cause="Target API renamed fields",
                      renames=[Rename(old=a, new=b) for a, b in found])


def run_debugger(state):
    start = time.perf_counter()
    prompt = (f"An API rejected a payload. Propose field renames that fix it.\n"
              f"Fields: {list(state['payload'])}\nError: {json.dumps(state['response'])}")
    plan, source = structured(RepairPlan, prompt, lambda: _offline(state["response"]))
    payload = dict(state["payload"])
    applied = 0
    for r in plan.renames:  # code applies the patch, so values cannot be altered
        if r.old in payload and r.new not in payload:
            payload[r.new] = payload.pop(r.old)
            applied += 1
    trace = TraceStep(agent_or_tool="SelfHealingDebuggerAgent",
                      model_used=source, status="HEALED" if applied else "GUARDRAIL_TRIGGERED",
                      latency_ms=round((time.perf_counter() - start) * 1000, 1),
                      summary=f"{plan.root_cause} | {applied} rename(s) via {source}",
                      payload_snapshot=payload)
    trace.step_num = len(state["traces"]) + 1
    return {"payload": payload, "repaired": applied > 0, "traces": state["traces"] + [trace.model_dump()]}
