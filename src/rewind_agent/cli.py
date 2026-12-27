"""Rewind CLI + tiny HTTP service (the Sprite's public face)."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .core import Evidence, GitHubConnector, MockGitHubConnector, RewindAgent


def demo(mock_connector: bool = False) -> int:
    """Two-phase demo. A real Sprite restore restarts the machine and
    kills this process, so phase 1 leaves a resume marker inside the
    checkpoint; running `rewind demo` again after the restart resumes
    at phase 2 and proves the filesystem came back."""
    work = Path.home() / "rewind-demo-work"
    work.mkdir(parents=True, exist_ok=True)
    marker = work / ".rewind" / "demo-phase.json"
    conn = MockGitHubConnector() if mock_connector else GitHubConnector()
    agent = RewindAgent(work, connector=conn)
    print(f"[boot] backend={agent.backend.name} workdir={work}")

    if not marker.exists():
        (work / "app.py").write_text("def add(a, b):\n    return a - b  # BUG\n")
        (work / "test_app.py").write_text(
            "from app import add\nassert add(2, 3) == 5\nprint('ok')\n")
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps({"phase": "awaiting-rewind"}))
        # Bad fix: verify fails, agent rewinds its whole Sprite.
        # On a real Sprite this process dies in the restore restart.
        r1 = agent.run_task(
            "bad-fix",
            "printf 'def add(a, b):\\n    return a * b\\n' > app.py",
            "python3 -B test_app.py")
        print(f"[task] bad-fix verdict={r1.verdict} rolled_back={r1.rolled_back}")
        # Local backend only: restore did not restart us, fall through.

    # Phase 2: we are back on the checkpointed filesystem.
    restored = (work / "app.py").read_text()
    print(f"[rewind] app.py after restore={restored!r}")
    assert "a - b" in restored, "restore did not bring back original app.py"
    marker.unlink(missing_ok=True)
    agent.evidence.add("resumed-after-rewind", {"app_py_restored": True})

    r2 = agent.run_task(
        "real-fix",
        "printf 'def add(a, b):\\n    return a + b\\n' > app.py",
        "python3 -B test_app.py")
    print(f"[task] real-fix verdict={r2.verdict} rolled_back={r2.rolled_back}")

    try:
        me = conn.whoami()
        print(f"[connector] github whoami login={me.get('login')} "
              f"mock={me.get('mock', False)}")
        agent.evidence.add("connector", {"provider": "github",
                                         "login": me.get("login")})
    except Exception as e:
        print(f"[connector] github unavailable: {e}")

    n = len(agent.evidence.path.read_text().splitlines())
    print(f"[evidence] {n} records, chain valid: "
          f"{Evidence.verify(agent.evidence.path)}")
    return 0 if r2.verdict == "PASS" else 1


def serve(port: int) -> None:
    work = Path(os.environ.get("REWIND_WORKDIR", ".")).resolve()
    agent = RewindAgent(work, connector=GitHubConnector())

    class H(BaseHTTPRequestHandler):
        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self._json({"agent": "rewind", "backend": agent.backend.name,
                            "chain_valid": Evidence.verify(agent.evidence.path)
                            if agent.evidence.path.exists() else True})
            elif self.path == "/whoami":
                try:
                    self._json(agent.connector.whoami())
                except Exception as e:
                    self._json({"error": str(e)}, 502)
            else:
                self._json({"error": "not found"}, 404)

        def do_POST(self):
            if self.path != "/task":
                return self._json({"error": "not found"}, 404)
            req = json.loads(self.rfile.read(
                int(self.headers.get("Content-Length", 0))) or b"{}")
            r = agent.run_task(req["label"], req["task"], req["verify"],
                               approve=req.get("approve", True))
            self._json({"verdict": r.verdict, "checkpoint": r.checkpoint_id,
                        "rolled_back": r.rolled_back})

        def log_message(self, *a):
            pass

    print(f"rewind serving on :{port} backend={agent.backend.name}")
    HTTPServer(("0.0.0.0", port), H).serve_forever()


def main() -> None:
    p = argparse.ArgumentParser(prog="rewind")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo"); d.add_argument("--mock-connector", action="store_true")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8080)
    sub.add_parser("whoami")
    a = p.parse_args()
    if a.cmd == "whoami":
        conn = GitHubConnector()
        print(f"[connector] gateway={conn.discover()}")
        me = conn.whoami()
        print(f"[connector] github whoami login={me.get('login')} "
              f"id={me.get('id')} (no Authorization header sent)")
        raise SystemExit(0)
    raise SystemExit(demo(a.mock_connector) if a.cmd == "demo" else serve(a.port))


if __name__ == "__main__":
    main()
