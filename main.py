import json
import os
import time
import uuid

from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse

from graph import build_graph
from guardrails.resilience import models
from schemas.models import RunRequest

app = FastAPI(title="AutoHeal-API")
graph = build_graph()


@app.get("/api/health")
def health():
    primary, fallback = models()
    return {"groq_configured": bool(os.getenv("GROQ_API_KEY")),
            "primary_model": primary, "fallback_model": fallback}


@app.post("/api/run")
def run(req: RunRequest):
    """Streams one JSON line per completed agent step, then a final summary line."""
    def events():
        t0, sent, state = time.perf_counter(), 0, {}
        start = {"raw_input": req.raw_input, "fault": req.fault,
                 "max_retries": req.max_retries, "traces": []}
        try:
            for state in graph.stream(start, stream_mode="values"):
                for step in state["traces"][sent:]:
                    yield json.dumps({"step": step}) + "\n"
                sent = len(state["traces"])
            yield json.dumps({"done": {
                "thread_id": str(uuid.uuid4()), "final_outcome": state["outcome"],
                "status_category": "SETTLED" if state["status"] == 200 else "DLQ",
                "total_latency_ms": round((time.perf_counter() - t0) * 1000),
                "traces": state["traces"]}}) + "\n"
        except Exception as e:
            print(f"Run failed: {e}")
            yield json.dumps({"error": "Pipeline failed. See server logs."}) + "\n"
    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.get("/")
def ui():
    return FileResponse("static/index.html")
