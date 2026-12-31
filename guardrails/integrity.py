"""Deterministic check that the money fields really come from the input (2-decimal currencies)."""
import re
from decimal import Decimal

SUPPORTED = {"USD": "$", "INR": "₹", "EUR": "€", "GBP": "£"}


def violations(raw: str, p: dict) -> list:
    numbers = [Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", raw)]
    cust = p["customer_id"].removeprefix("cus_")
    out = []
    if not cust or not re.search(rf"\b(cus_)?{re.escape(cust)}\b", raw):
        out.append("customer_id not found in input")
    else:
        numbers = [n for n in numbers if str(n) != cust]
    if p["amount_cents"] <= 0 or Decimal(p["amount_cents"]) / 100 not in numbers:
        out.append("amount not found in input")
    code = p["iso_currency"]
    if code not in SUPPORTED or not (code.lower() in raw.lower() or SUPPORTED[code] in raw):
        out.append("currency missing or unsupported")
    return out
