import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from rewind_agent.core import (Evidence, GitHubConnector,
                               MockGitHubConnector, RewindAgent)


def make(tmp_path):
    (tmp_path / "app.py").write_text("x = 1\n")
    return RewindAgent(tmp_path, connector=MockGitHubConnector())


def test_bad_task_rolls_back(tmp_path):
    a = make(tmp_path)
    r = a.run_task("bad", "printf 'x = 2\\n' > app.py", "grep -q 'x = 1' app.py")
    assert r.verdict == "FAIL" and r.rolled_back
    assert (tmp_path / "app.py").read_text() == "x = 1\n"


def test_good_task_commits(tmp_path):
    a = make(tmp_path)
    r = a.run_task("good", "printf 'x = 2\\n' > app.py", "grep -q 'x = 2' app.py")
    assert r.verdict == "PASS" and not r.rolled_back
    assert (tmp_path / "app.py").read_text() == "x = 2\n"


def test_unapproved_rolls_back(tmp_path):
    a = make(tmp_path)
    r = a.run_task("gate", "printf 'x = 9\\n' > app.py", "true", approve=False)
    assert r.rolled_back and (tmp_path / "app.py").read_text() == "x = 1\n"


def test_evidence_chain_and_tamper(tmp_path):
    a = make(tmp_path)
    a.run_task("t", "true", "true")
    assert Evidence.verify(a.evidence.path)
    lines = a.evidence.path.read_text().splitlines()
    lines[0] = lines[0].replace("checkpoint", "forged!!")
    a.evidence.path.write_text("\n".join(lines) + "\n")
    assert not Evidence.verify(a.evidence.path)


def test_discovery_parses_connected_json():
    # Shape verified live on a real Sprite, 27 Dec 2026.
    out = ('{"match":"connected","connector":{"gateway_base_url":'
           '"http://sprite.internal/v1/gateway/github/conn123"}}')
    assert GitHubConnector.parse_discovery(out) == \
        "http://sprite.internal/v1/gateway/github/conn123"
    assert GitHubConnector.parse_discovery('{"match":"available"}') is None
    assert GitHubConnector.parse_discovery("not json") is None


def test_connector_needs_no_key(tmp_path):
    a = make(tmp_path)
    assert a.connector.whoami()["login"] == "rewind-demo"
    out = a.report_to_github("Ghost-Quantum/rewind-agent")
    assert out["mock"] is True
