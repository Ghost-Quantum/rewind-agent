"""Rewind: a personal agent that checkpoints itself before risky work.

Runs on a Fly.io Sprite. Before any task it snapshots its own computer
(Sprites checkpoint via sprite-env when inside a Sprite, local directory
snapshot otherwise), runs the task, verifies independently, and rolls
back on failure. Outside services are reached only through a Sprites
connector gateway, so no API key ever enters the Sprite.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path


# ---------- evidence: hash-chained log ----------
class Evidence:
    def __init__(self, path: Path):
        self.path = path
        self.prev = "0" * 64
        if path.exists():
            for line in path.read_text().splitlines():
                if line.strip():
                    self.prev = json.loads(line)["hash"]

    def add(self, kind: str, data: dict) -> dict:
        rec = {"ts": time.time(), "kind": kind, "data": data, "prev": self.prev}
        rec["hash"] = hashlib.sha256(
            json.dumps(rec, sort_keys=True).encode()).hexdigest()
        self.prev = rec["hash"]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        return rec

    @staticmethod
    def verify(path: Path) -> bool:
        if not path.exists():
            return True
        prev = "0" * 64
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            h = rec.pop("hash")
            if rec["prev"] != prev:
                return False
            if hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest() != h:
                return False
            prev = h
        return True


# ---------- checkpoint backends ----------
class LocalSnapshot:
    """Directory snapshot used off-Sprite (dev/demo). Same contract."""
    name = "local-snapshot"

    def __init__(self, workdir: Path, store: Path):
        self.workdir, self.store = workdir, store

    def checkpoint(self, label: str) -> str:
        cid = f"local-{int(time.time())}-{label}"
        dest = self.store / cid
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(self.workdir, dest,
                        ignore=shutil.ignore_patterns(".rewind", "__pycache__"))
        return cid

    def restore(self, cid: str) -> None:
        src = self.store / cid
        for child in self.workdir.iterdir():
            if child.name == ".rewind":
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        for child in src.iterdir():
            if child.is_dir():
                shutil.copytree(child, self.workdir / child.name)
            else:
                shutil.copy2(child, self.workdir / child.name)


class SpriteCheckpoint:
    """Real Sprites checkpoint from inside the Sprite via sprite-env.

    Docs: inside a Sprite, `sprite-env` creates checkpoints; restoring
    replaces the writable filesystem overlay and restarts the Sprite.
    """
    name = "sprites-checkpoint"

    @staticmethod
    def available() -> bool:
        return shutil.which("sprite-env") is not None and Path("/.sprite").exists()

    def checkpoint(self, label: str) -> str:
        out = subprocess.run(["sprite-env", "checkpoint", "create",
                              "--comment", f"rewind:{label}"],
                             capture_output=True, text=True, timeout=120)
        if out.returncode != 0:
            raise RuntimeError(f"sprite-env checkpoint failed: {out.stderr.strip()}")
        # sprite-env prints JSON with checkpoint_id "cp:...:vN"; restore
        # only accepts the local id ("vN") — verified live 27 Dec 2026.
        try:
            data = json.loads(out.stdout)
            return data["drives"][0]["local_id"]
        except (ValueError, KeyError, IndexError, TypeError):
            return out.stdout.strip().split()[-1] if out.stdout.strip() else label

    def restore(self, cid: str) -> None:
        # Restarts the Sprite; the agent comes back on the old filesystem.
        out = subprocess.run(["sprite-env", "checkpoint", "restore", cid],
                             capture_output=True, text=True, timeout=120)
        if out.returncode != 0:
            raise RuntimeError(
                f"sprite-env restore failed: {out.stderr.strip() or out.stdout.strip()}")


# ---------- connector: GitHub through the Sprites gateway ----------
class GitHubConnector:
    """Calls GitHub through the Sprites connector gateway.

    The gateway holds the credential outside the Sprite; requests carry
    no Authorization header. Sprites 2: http://sprite.internal/v1/gateway
    Sprites 1: https://api.sprites.dev/v1/gateway
    """
    def __init__(self, gateway: str | None = None, connection_id: str | None = None):
        self.gateway = (gateway or os.environ.get(
            "REWIND_GATEWAY", "http://sprite.internal/v1/gateway")).rstrip("/")
        self.connection_id = connection_id or os.environ.get("REWIND_GITHUB_CONNECTION", "")

    @staticmethod
    def parse_discovery(stdout: str) -> str | None:
        """Extract gateway_base_url from `sprite-env connectors find` JSON.

        Verified live 27 Dec 2026: output is one JSON object with
        match="connected" and connector.gateway_base_url. Returns None
        when no connected connector is present."""
        try:
            data = json.loads(stdout)
        except (ValueError, TypeError):
            return None
        if data.get("match") != "connected":
            return None
        url = (data.get("connector") or {}).get("gateway_base_url")
        return url.rstrip("/") if url else None

    def discover(self) -> str:
        """Ask sprite-env where this Sprite's GitHub connector lives."""
        if shutil.which("sprite-env"):
            out = subprocess.run(["sprite-env", "connectors", "find", "github"],
                                 capture_output=True, text=True, timeout=30)
            if out.returncode == 0:
                url = self.parse_discovery(out.stdout)
                if url:
                    return url
        if self.connection_id:
            return f"{self.gateway}/github/{self.connection_id}"
        raise RuntimeError(
            "No GitHub connector found. Add one in the Fly dashboard "
            "(org > Connectors > GitHub), grant this Sprite access, retry.")

    def call(self, method: str, path: str, payload: dict | None = None) -> dict:
        base = self.discover()
        req = urllib.request.Request(
            f"{base}/{path.lstrip('/')}", method=method,
            data=json.dumps(payload).encode() if payload else None,
            headers={"Content-Type": "application/json",
                     "Accept": "application/vnd.github+json"})
        # Deliberately NO Authorization header: the key stays off-Sprite.
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read() or b"{}")

    def whoami(self) -> dict:
        return self.call("GET", "/user")

    def file_evidence_issue(self, repo: str, title: str, body: str) -> dict:
        return self.call("POST", f"/repos/{repo}/issues",
                         {"title": title, "body": body})


class MockGitHubConnector(GitHubConnector):
    """Local demo stand-in, clearly labeled. Never used on a Sprite."""
    def call(self, method, path, payload=None):
        return {"mock": True, "method": method, "path": path,
                "login": "rewind-demo", "html_url": "mock://evidence"}


# ---------- the agent ----------
@dataclass
class TaskResult:
    verdict: str
    checkpoint_id: str
    task_code: int
    verify_code: int
    rolled_back: bool
    evidence: list = field(default_factory=list)


class RewindAgent:
    def __init__(self, workdir: Path, connector: GitHubConnector | None = None):
        self.workdir = workdir
        self.state = workdir / ".rewind"
        self.state.mkdir(parents=True, exist_ok=True)
        self.evidence = Evidence(self.state / "evidence.jsonl")
        self.backend = (SpriteCheckpoint() if SpriteCheckpoint.available()
                        else LocalSnapshot(workdir, self.state / "snapshots"))
        self.connector = connector

    def run_task(self, label: str, task_cmd: str, verify_cmd: str,
                 approve: bool = True) -> TaskResult:
        cid = self.backend.checkpoint(label)
        self.evidence.add("checkpoint", {"id": cid, "backend": self.backend.name,
                                         "label": label})
        task = subprocess.run(task_cmd, shell=True, cwd=self.workdir,
                              capture_output=True, text=True, timeout=300)
        verify = subprocess.run(verify_cmd, shell=True, cwd=self.workdir,
                                capture_output=True, text=True, timeout=300)
        passed = verify.returncode == 0
        self.evidence.add("verdict", {"label": label, "passed": passed,
                                      "task_code": task.returncode,
                                      "verify_code": verify.returncode,
                                      "verify_tail": verify.stdout[-300:]})
        rolled = False
        if not passed or not approve:
            self.backend.restore(cid)
            rolled = True
            self.evidence.add("rollback", {"id": cid,
                                           "reason": "verify-fail" if not passed
                                           else "not-approved"})
        else:
            self.evidence.add("commit", {"id": cid, "label": label})
        return TaskResult("PASS" if passed and approve else "FAIL",
                          cid, task.returncode, verify.returncode, rolled)

    def report_to_github(self, repo: str) -> dict:
        """File the evidence log as a GitHub issue via the connector."""
        if not self.connector:
            raise RuntimeError("no connector configured")
        lines = (self.evidence.path.read_text().splitlines()[-20:]
                 if self.evidence.path.exists() else ["(no runs yet)"])
        body = ("Rewind evidence (hash-chained, key never entered the Sprite):\n\n"
                "```json\n" + "\n".join(lines) + "\n```\n"
                f"Chain valid: {Evidence.verify(self.evidence.path)}")
        return self.connector.file_evidence_issue(
            repo, "Rewind run evidence", body)
