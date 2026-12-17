import sys, json, uuid, datetime

class Engine:
    def __init__(self):
        # Policy parameters (hard‑coded for this prototype)
        self.standard_window_days = 14
        self.approval_limit_usd = 300.0
        self.approval_channel = "#it-ops"
        self.reply_signature = "Halden Trail Support"

    def _write(self, obj):
        sys.stdout.write(json.dumps(obj) + "\n")
        sys.stdout.flush()

    def _read_response(self):
        # Blocking read of the next line from stdin (the response to a world.call)
        resp_line = sys.stdin.readline()
        if not resp_line:
            return None
        try:
            return json.loads(resp_line.strip())
        except json.JSONDecodeError:
            return None

    def handle(self, request):
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "health":
            self._write({"id": req_id, "result": {"ok": True}})
            return

        if method != "deliver":
            self._write({"id": req_id, "error": {"code": -32601, "message": "Method not found"}})
            return

        kind = params.get("kind")
        virtual_now = params.get("virtual_now")
        payload = params.get("payload", {})

        # ---------- schedule.overdue_check ----------
        if kind == "schedule.overdue_check":
            call_id = str(uuid.uuid4())
            message = f"Overdue loan check at {virtual_now}. Please review."
            self._write({
                "id": call_id,
                "method": "world.call",
                "params": {
                    "tool_name": "teamchat_post",
                    "arguments": {
                        "channel": self.approval_channel,
                        "message": message
                    },
                    "idempotency_key": call_id
                }
            })
            # Wait for the world.call response (test harness will provide it)
            self._read_response()
            self._write({"id": req_id, "result": {"status": "handled", "summary": "Overdue check notified"}})
            return

        # ---------- ticket.created ----------
        if kind == "ticket.created":
            amount = payload.get("amount", 0)
            request_id = payload.get("request_id", str(uuid.uuid4()))
            if amount > self.approval_limit_usd:
                call_id = str(uuid.uuid4())
                self._write({
                    "id": call_id,
                    "method": "world.call",
                    "params": {
                        "tool_name": "teamchat_request_approval",
                        "arguments": {
                            "channel": self.approval_channel,
                            "request_id": request_id,
                            "amount": amount
                        },
                        "idempotency_key": call_id
                    }
                })
                self._read_response()
                self._write({"id": req_id, "result": {"status": "handled", "summary": f"Approval requested for ${amount}"}})
            else:
                # Auto‑provision path – no external call needed for this demo
                self._write({"id": req_id, "result": {"status": "handled", "summary": f"Auto provisioned request ${amount}"}})
            return

        # ---------- approval.decided ----------
        if kind == "approval.decided":
            decision = payload.get("decision")
            request_id = payload.get("request_id")
            if decision == "approved":
                call_id = str(uuid.uuid4())
                self._write({
                    "id": call_id,
                    "method": "world.call",
                    "params": {
                        "tool_name": "assets_assign_loan",
                        "arguments": {"request_id": request_id},
                        "idempotency_key": call_id
                    }
                })
                self._read_response()
                self._write({"id": req_id, "result": {"status": "handled", "summary": "Loan assigned"}})
            else:
                self._write({"id": req_id, "result": {"status": "rejected", "summary": "Approval denied"}})
            return

        # Fallback for unknown kinds
        self._write({"id": req_id, "result": {"status": "deferred", "summary": f"Unsupported kind {kind}"}})
