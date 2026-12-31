from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class Payment(BaseModel):
    customer_id: str = Field(description="'cus_' + the customer number from the input")
    amount_cents: int = Field(description="Amount in minor units, e.g. 12.50 -> 1250. 0 if missing")
    iso_currency: str = Field(description="Uppercase ISO-4217 code. Empty if missing")


class Rename(BaseModel):
    old: str
    new: str


class RepairPlan(BaseModel):
    root_cause: str
    renames: List[Rename] = Field(description="Field renames only. Values can never change")


class TraceStep(BaseModel):
    step_num: int = 0
    model_used: str = "deterministic code"
    agent_or_tool: str
    status: Literal["SUCCESS", "ERROR", "HEALED", "GUARDRAIL_TRIGGERED"]
    latency_ms: float
    summary: str
    payload_snapshot: Optional[Dict[str, Any]] = None


class RunRequest(BaseModel):
    raw_input: str = Field(max_length=2000)
    fault: Literal["none", "drift", "rate_limit", "auth"] = "drift"
    max_retries: int = Field(default=3, ge=1, le=5)
