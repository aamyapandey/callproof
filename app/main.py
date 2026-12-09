from __future__ import annotations
import os
import time
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import analytics, agents as agent_registry
from .evaluation import runner, store, compare as cmp
from .evaluation.voice_sim import PROFILES
from .rules_agent import RulesAgent

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="VoiceDesk", version="1.0")


def make_agent():
    mode = os.getenv("VOICEDESK_AGENT", "").lower()
    if mode == "claude" or (mode != "rules" and os.getenv("ANTHROPIC_API_KEY")):
        from .llm_agent import ClaudeAgent
        return ClaudeAgent()
    return RulesAgent()


agent = make_agent()


class ChatIn(BaseModel):
    session_id: str
    text: str


@app.post("/api/chat")
def chat(body: ChatIn):
    t0 = time.perf_counter()
    r = agent.reply(body.session_id, body.text)
    ms = (time.perf_counter() - t0) * 1000
    analytics.log_turn(body.session_id, body.text, r.reply, r.intent, ms, r.fallback, r.tools, r.outcome, r.done)
    return {"reply": r.reply, "intent": r.intent, "outcome": r.outcome, "done": r.done,
            "fallback": r.fallback, "latency_ms": round(ms, 1)}


@app.get("/api/metrics")
def get_metrics():
    return analytics.metrics()


@app.post("/api/reset")
def reset():
    global agent
    analytics.reset()
    agent = make_agent()
    return {"ok": True}


@app.get("/api/health")
def health():
    return {"status": "ok", "agent_mode": agent.mode}


class RunIn(BaseModel):
    agent: str
    profile: str = "clean"
    label: str = ""
    baseline_id: int | None = None


@app.get("/api/agents")
def list_agents():
    return [{"id": k, "label": v["label"]} for k, v in agent_registry.AGENTS.items()]


@app.get("/api/profiles")
def list_profiles():
    return list(PROFILES)


@app.get("/api/scenarios")
def list_scenarios():
    return [{k: sc[k] for k in ("id", "name", "story", "tags")} for sc in runner.load_scenarios()]


@app.post("/api/runs")
def create_run(body: RunIn):
    if body.agent not in agent_registry.AGENTS:
        raise HTTPException(404, "unknown agent")
    if body.profile not in PROFILES:
        raise HTTPException(400, "unknown profile")
    baseline = store.get(body.baseline_id) if body.baseline_id else None
    run = runner.run_suite(body.agent, body.profile, baseline=baseline)
    run_id = store.save(run, body.label)
    return {"id": run_id, "summary": run["summary"], "gate": run["gate"]}


@app.get("/api/runs")
def runs():
    return store.list_runs()


@app.get("/api/runs/{run_id}")
def get_run(run_id: int):
    run = store.get(run_id)
    if not run:
        raise HTTPException(404, "run not found")
    return run


@app.get("/api/compare")
def compare_runs(base: int, cand: int):
    b, c = store.get(base), store.get(cand)
    if not b or not c:
        raise HTTPException(404, "run not found")
    return {"base": {"id": base, "agent": b["agent_label"], "profile": b["profile"]},
            "cand": {"id": cand, "agent": c["agent_label"], "profile": c["profile"]}, **cmp.compare(b, c)}


@app.delete("/api/runs")
def clear_runs():
    store.clear()
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(STATIC / "callproof.html")


@app.get("/demo")
def demo():
    return FileResponse(STATIC / "index.html")


@app.get("/dashboard")
def dashboard():
    return FileResponse(STATIC / "dashboard.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
