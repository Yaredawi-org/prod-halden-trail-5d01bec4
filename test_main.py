import subprocess, json, sys

def run_process():
    return subprocess.Popen(
        [sys.executable, "main.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        bufsize=1,
    )

def send_req(proc, req):
    proc.stdin.write(json.dumps(req) + "\n")
    proc.stdin.flush()

def read_resp(proc):
    line = proc.stdout.readline()
    return json.loads(line)

def test_health():
    proc = run_process()
    send_req(proc, {"id": "1", "method": "health", "params": {}})
    resp = read_resp(proc)
    assert resp["id"] == "1"
    assert resp["result"]["ok"] is True
    proc.terminate()

def test_deliver_with_world_call():
    proc = run_process()
    # health handshake
    send_req(proc, {"id": "h", "method": "health", "params": {}})
    _ = read_resp(proc)
    # deliver request
    deliver_req = {
        "id": "d1",
        "method": "deliver",
        "params": {
            "kind": "ticket.created",
            "virtual_now": "2023-01-01T00:00:00Z",
            "payload": {"ticket_id": "T123", "amount": 500}
        }
    }
    send_req(proc, deliver_req)
    # expect world.call
    call = read_resp(proc)
    assert call["method"] == "world.call"
    cid = call["id"]
    # respond to world.call
    send_req(proc, {"id": cid, "result": {"ok": True}})
    # final deliver response
    final = read_resp(proc)
    assert final["id"] == "d1"
    assert final["result"]["status"] == "handled"
    assert "v1" in final["result"]["summary"]
    proc.terminate()
