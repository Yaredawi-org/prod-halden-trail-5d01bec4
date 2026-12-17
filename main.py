import sys, json, uuid

def write_line(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()

def read_line():
    return sys.stdin.readline()

def handle_health(req):
    write_line({"id": req["id"], "result": {"ok": True}})

def handle_deliver(req):
    params = req.get("params", {})
    kind = params.get("kind")
    payload = params.get("payload", {})
    # Emit a world.call to helpdesk_reply (generic handling)
    cid = str(uuid.uuid4())
    call = {
        "id": cid,
        "method": "world.call",
        "params": {
            "tool_name": "helpdesk_reply",
            "arguments": {
                "message": f"Processed {kind}",
                "ticket_id": payload.get("ticket_id")
            },
            "idempotency_key": str(uuid.uuid4())
        }
    }
    write_line(call)
    # Wait for response to the world.call
    while True:
        line = read_line()
        if not line:
            continue
        try:
            resp = json.loads(line)
        except json.JSONDecodeError:
            continue
        if resp.get("id") == cid:
            break
    # Respond to the original deliver request
    result = {"status": "handled", "summary": f"Processed by version v1"}
    write_line({"id": req["id"], "result": result})

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method")
        if method == "health":
            handle_health(req)
        elif method == "deliver":
            handle_deliver(req)
        else:
            write_line({"id": req.get("id"), "error": {"code": -32601, "message": "Method not found"}})

if __name__ == "__main__":
    main()
