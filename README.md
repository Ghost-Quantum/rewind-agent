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
rewind demo            # bad fix -> rewind, real fix -> kept, GitHub whoami
rewind serve --port 8080
```

Locally, with the connector mocked and labeled as such:

```bash
PYTHONPATH=src python3 -m rewind_agent.cli demo --mock-connector
```

Demo output (local backend, mock connector — honest labels):

```
[boot] backend=local-snapshot workdir=/tmp/rewind-demo-...
[task] bad-fix verdict=FAIL rolled_back=True app.py='def add(a, b):\n    return a - b  # BUG\n'
[task] real-fix verdict=PASS rolled_back=False
[connector] github whoami login=rewind-demo mock=True
[evidence] 7 records, chain valid: True
```

HTTP face: `GET /` status + chain validity, `GET /whoami` GitHub identity
via connector, `POST /task {label, task, verify, approve}`.

## Tests

5 tests: rollback restores pre-task bytes, verified task commits,
unapproved change rolls back, evidence chain detects tampering, connector
report needs no key.

## Status (honest)

Code-complete and verified locally (5/5 tests, demo above). Live Sprite
run pending Fly account signup (Free plan, $1 credit, no card) + GitHub
connector grant; the on-Sprite path uses only documented `sprite-env`
checkpoint and connector-gateway surfaces.

MIT. Built by GHOST CORP QUANTUM.
