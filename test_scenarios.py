"""Offline tests of all recovery paths: python test_scenarios.py"""
import os
from graph import build_graph

os.environ.pop("GROQ_API_KEY", None)
GOOD = '{"user": "99481", "total": "$49.99", "curr": "usd"}'
for raw, fault, expect in [
    (GOOD, "none", "SETTLED in 1"), (GOOD, "drift", "SETTLED in 2"),
    ("customer_ref=88210 | charge_inr=1499.00 | currency_code=inr", "none", "SETTLED in 1"),
    (GOOD, "rate_limit", "SETTLED in 2"), (GOOD, "auth", "DEAD-LETTERED after 1"),
    ('{"user": "99481", "curr": "usd"}', "none", "DEAD-LETTERED after 0"),
]:
    out = build_graph().invoke({"raw_input": raw, "fault": fault, "max_retries": 3, "traces": []})["outcome"]
    assert out.startswith(expect), (fault, out)
    print("PASS", fault, out)
