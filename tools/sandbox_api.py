"""Built-in mock payment API. `fault` changes the server's behaviour, not the agent's."""
import uuid

V1 = ["customer_id", "amount_cents", "iso_currency"]
V2 = {"amount_cents": "amount_minor", "iso_currency": "currency"}


def execute_target_webhook(payload: dict, attempt: int, fault: str):
    if fault == "auth":
        return 401, {"error": "Unauthorized"}
    if fault == "rate_limit" and attempt == 1:
        return 429, {"error": "Too Many Requests", "retry_after": 1}
    fields = [V2.get(f, f) for f in V1] if fault == "drift" else V1
    errors = [f"'{old}' was renamed to '{new}'" for old, new in V2.items()
              if fault == "drift" and old in payload]
    errors += [f"missing '{f}'" for f in fields if not payload.get(f)]
    if errors:
        return 422, {"error": "SchemaValidationError", "details": errors}
    return 200, {"status": "settled", "transaction_id": f"txn_{uuid.uuid4().hex[:10]}"}
