import json
import os
import hmac
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agent import run_task

PORT = 8765
OWNER = "Jihadassi"
TOKEN = os.environ.get("RUNNER_TOKEN")

busy = False
results = []
lock = threading.Lock()


def execute_task(issue_number, specification):
    global busy

    print(f"Starting issue #{issue_number}", flush=True)

    result = run_task(issue_number, specification)

    with lock:
        results.append(result)
        busy = False

    print(f"Issue #{issue_number}: {result['status']}", flush=True)


class RunnerHandler(BaseHTTPRequestHandler):

    def respond(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        provided = self.headers.get("Authorization", "")

        if hmac.compare_digest(provided, f"Bearer {TOKEN}"):
            return True

        self.respond(401, {"error": "Unauthorized"})
        return False

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, {"status": "ok", "busy": busy})

        elif self.path == "/results":
            if self.authorized():
                with lock:
                    self.respond(200, {"results": list(results)})

        else:
            self.respond(404, {"error": "Not found"})

    def do_POST(self):
        global busy

        if not self.authorized():
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
            number = data["issue_number"]

            if type(number) is not int or number < 1:
                raise ValueError()

        except (ValueError, KeyError, TypeError):
            self.respond(400, {"error": "Invalid request"})
            return

        if self.path == "/start":
            if data.get("author") != OWNER:
                self.respond(403, {"error": "Invalid author"})
                return

            specification = data.get("specification")

            if not isinstance(specification, str) or not specification.strip():
                self.respond(400, {"error": "Missing specification"})
                return

            with lock:
                if busy or results:
                    self.respond(409, {"error": "Runner unavailable"})
                    return

                busy = True

            threading.Thread(
                target=execute_task,
                args=(number, specification),
                daemon=True
            ).start()

            self.respond(202, {
                "status": "started",
                "issue_number": number
            })

        elif self.path == "/ack":
            with lock:
                results[:] = [
                    r for r in results
                    if r["issue_number"] != number
                ]

            self.respond(200, {"status": "acknowledged"})

        else:
            self.respond(404, {"error": "Not found"})


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("RUNNER_TOKEN is missing")

    print(f"Runner started on port {PORT}", flush=True)
    print("Waiting for tasks from n8n...", flush=True)

    ThreadingHTTPServer(
        ("0.0.0.0", PORT),
        RunnerHandler
    ).serve_forever()
