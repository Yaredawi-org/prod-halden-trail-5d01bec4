import subprocess, json, sys, time
import pytest

@pytest.fixture(scope="module")
def proc():
    # Start the application as a subprocess
    p = subprocess.Popen(
        [sys.executable, "-u", "app.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    # Give it a moment to start
    time.sleep(0.1)
    yield p
    p.terminate()
    p.wait()

def send_request(p, request):
    line = json.dumps(request)
    p.stdin.write(line + "\n")
    p.stdin.flush()
    # Read the next JSON line from stdout
    resp_line = p.stdout.readline()
    return json.loads(resp_line.strip())

def read_next(p):
    line = p.stdout.readline()
    return json.loads(line.strip())

def test_health(proc):
    req = {"id": "h1", "method": "health", "params": {}}
    resp = send_request(proc, req)
    assert resp["id"] == "h1"
    assert resp["result"]["ok"] is True

def test_schedule_overdue_check(proc):
    req = {
        "id": "s1",
        "method": "deliver",
        "params": {
            "kind": "schedule.overdue_check",
            "virtual_now": "2023-10-10T00:00:00",
            "payload": {}
        }
    }
    # Send request
    proc.stdin.write(json.dumps(req) + "\n")
    proc.stdin.flush()
    # First response should be a world.call
    call = read_next(proc)
    assert call["method"] == "world.call"
    assert call["params"]["tool_name"] == "teamchat_post"
    call_id = call["id"]
    # Respond to the world.call
    proc.stdin.write(json.dumps({"id": call_id, "result": {"ok": True}}) + "\n")
    proc.stdin.flush()
    # Final deliver response
    final = read_next(proc)
    assert final["id"] == "s1"
    assert final["result"]["status"] == "handled"

def test_ticket_created_requires_approval(proc):
    req = {
        "id": "t1",
        "method": "deliver",
        "params": {
            "kind": "ticket.created",
            "virtual_now": "2023-10-10T00:00:00",
            "payload": {"amount": 500, "request_id": "req-123"}
        }
    }
    proc.stdin.write(json.dumps(req) + "\n")
    proc.stdin.flush()
    call = read_next(proc)
    assert call["method"] == "world.call"
    assert call["params"]["tool_name"] == "teamchat_request_approval"
    call_id = call["id"]
    # Simulate approval service response
    proc.stdin.write(json.dumps({"id": call_id, "result": {"ok": True}}) + "\n")
    proc.stdin.flush()
    final = read_next(proc)
    assert final["id"] == "t1"
    assert final["result"]["status"] == "handled"
    assert "Approval requested" in final["result"]["summary"]

def test_ticket_created_auto_provision(proc):
    req = {
        "id": "t2",
        "method": "deliver",
        "params": {
            "kind": "ticket.created",
            "virtual_now": "2023-10-10T00:00:00",
            "payload": {"amount": 100, "request_id": "req-124"}
        }
    }
    resp = send_request(proc, req)
    assert resp["id"] == "t2"
    assert resp["result"]["status"] == "handled"
    assert "Auto provisioned" in resp["result"]["summary"]
