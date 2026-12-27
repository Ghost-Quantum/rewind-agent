# Rewind — the personal agent that can undo itself

Built during Fly.io Hack-mas 2026 (26 Dec 2026 – 1 Jan 2027).

A personal agent that lives on a Fly.io Sprite and treats its own computer
as reversible. Before any risky task — a migration, a refactor, a config
edit — Rewind **checkpoints its own Sprite**, runs the task, verifies the
result independently, and **rolls the whole machine back** if verification
fails or you don't approve. Every checkpoint, verdict and rollback is
hash-chained into an evidence log.

Outside services are reached only through a **Sprites connector**: Rewind
calls GitHub through the Sprites gateway
(`http://sprite.internal/v1/gateway/github/<connection_id>/...`), so the
GitHub credential never enters the Sprite. Requests carry no
`Authorization` header at all — the gateway attaches the key outside the
VM, where prompt injection and runaway code can't read it.

## How it works

| Step | Mechanism |
|---|---|
| Checkpoint itself | `sprite-env checkpoint create` inside the Sprite (filesystem snapshot) |
| Run the task | shell command in the agent's workdir |
| Verify independently | separate verify command; exit code is the verdict |
| Roll back | `sprite-env checkpoint restore` — whole filesystem rewinds, Sprite restarts |
| Approval gate | verified change still rolls back if not approved |
| Evidence | SHA-256 hash-chained JSONL log; tampering is detectable |
| GitHub, key off-Sprite | Sprites connector gateway; `sprite-env connectors find github` discovery, no auth header |

Off-Sprite (local dev/demo) the same contract runs on a directory-snapshot
backend, clearly labeled `local-snapshot`. On a Sprite it auto-detects
`sprite-env` + `/.sprite` and uses real Sprites checkpoints.

## Run it

On a Sprite (after adding a GitHub connector in the Fly dashboard —
org → Connectors → GitHub — and granting the Sprite access):

```bash
pip install .
rewind whoami          # GitHub identity via connector gateway, no auth header
rewind demo            # phase 1: bad fix -> Sprite rewinds + restarts
rewind demo            # phase 2 (after restart): resumes, real fix kept
rewind serve --port 8080
```

Locally, with the connector mocked and labeled as such:

```bash
PYTHONPATH=src python3 -m rewind_agent.cli demo --mock-connector
```

Live demo output (real Sprite `rewind-agent`, org `email-result`,
27 Dec 2026). Phase 1 checkpoints, applies a bad fix, verification
fails, and the restore restarts the whole Sprite — the phase-1 process
dies with the machine, which is the point. Phase 2 resumes from a
marker left inside the checkpoint:

```
$ rewind demo        # phase 1: websocket drops as the Sprite restarts
$ cat ~/rewind-demo-work/app.py
def add(a, b):
    return a - b  # BUG          <- original bytes, bad fix gone
$ rewind demo        # phase 2
[boot] backend=sprites-checkpoint workdir=/home/sprite/rewind-demo-work
[rewind] app.py after restore='def add(a, b):\n    return a - b  # BUG\n'
[task] real-fix verdict=PASS rolled_back=False
[connector] github whoami login=Ghost-Quantum mock=False
[evidence] 9 records, chain valid: True
```

Connector proof, same Sprite, 27 Dec 2026 — discovery returns
`match: connected` with a `gateway_base_url`, and the call carries no
Authorization header and no key exists in the Sprite's environment:

```
$ rewind whoami
[connector] gateway=http://sprite.internal/v1/gateway/github/<connection_id>
[connector] github whoami login=Ghost-Quantum id=357796776 (no Authorization header sent)
$ env | grep -iE 'github|token|api_key'
(no matches — the credential never entered the Sprite)
```

Live-run lessons baked into the code: `sprite-env checkpoint create`
returns JSON and restore only accepts the local id (`vN`), `/tmp` is
not checkpointed (workdir lives on the rootfs), a restore is a
machine restart so the agent resumes from state inside the checkpoint,
and `sprite-env connectors find` returns JSON whose
`connector.gateway_base_url` is the call base.

HTTP face: `GET /` status + chain validity, `GET /whoami` GitHub identity
via connector, `POST /task {label, task, verify, approve}`.

## Tests

6 tests: rollback restores pre-task bytes, verified task commits,
unapproved change rolls back, evidence chain detects tampering, connector
report needs no key, discovery JSON parsing.

## Status (honest)

Verified live on a real Sprite (27 Dec 2026, output above): checkpoint,
bad-fix rewind with full machine restart, resume, real-fix PASS,
evidence chain valid, and the GitHub connector call end to end —
discovery `match: connected`, whoami `Ghost-Quantum` through the
gateway with no Authorization header and no key on the Sprite. 6/6
local tests. Nothing in the demo path is mocked on the Sprite.

MIT. Built by GHOST CORP QUANTUM.
