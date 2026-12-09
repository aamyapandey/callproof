from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


def test_health_and_pages():
    assert c.get("/api/health").json()["agent_mode"] == "rules"
    assert c.get("/").status_code == 200
    assert c.get("/dashboard").status_code == 200


def test_chat_logs_turns_and_metrics():
    c.post("/api/reset")
    r = c.post("/api/chat", json={"session_id": "t1", "text": "What are your opening hours?"}).json()
    assert r["outcome"] == "info" and r["latency_ms"] >= 0
    m = c.get("/api/metrics").json()
    assert m["sessions"] == 1 and m["task_success_rate"] == 1.0
    assert m["recent"][0]["user_text"] == "What are your opening hours?"


def test_run_compare_flow_through_api():
    c.delete("/api/runs")
    a = c.post("/api/runs", json={"agent": "v0_flawed", "profile": "clean"}).json()
    b = c.post("/api/runs", json={"agent": "v1_rules", "profile": "clean", "baseline_id": a["id"]}).json()
    assert a["gate"]["verdict"] == "HOLD" and b["gate"]["verdict"] == "SHIP"
    cmpd = c.get(f"/api/compare?base={a['id']}&cand={b['id']}").json()
    assert len(cmpd["changes"]["fixed"]) >= 4 and cmpd["changes"]["regressed"] == []
    run = c.get(f"/api/runs/{b['id']}").json()
    assert run["results"][0]["turns"][0]["said"]
    assert c.get("/api/runs/99999").status_code == 404
    assert c.post("/api/runs", json={"agent": "nope"}).status_code == 404
    assert len(c.get("/api/scenarios").json()) == 17
