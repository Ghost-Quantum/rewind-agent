# Hack-mas demo post draft — DO NOT POST without founder exact-text approval

## X post (tag @flydotio, attach demo video/screen recording)
My Hack-mas agent lives on a @flydotio Sprite and can undo itself.

Before a risky task it checkpoints its own Sprite, runs the task, verifies independently — and rewinds the whole machine if verification fails.

GitHub is reached through a Sprites connector, so the key never enters the Sprite. No Authorization header at all.

Code: https://github.com/Ghost-Quantum/rewind-agent

## Submission form fields
- Code: https://github.com/Ghost-Quantum/rewind-agent
- Demo: <X post URL after founder-approved posting>
- Description: Rewind is a personal agent on a Fly.io Sprite that checkpoints itself before risky work, verifies independently, and rolls the whole Sprite back on failure or without approval, with a hash-chained evidence log. It calls GitHub through a Sprites connector gateway, so the credential never enters the Sprite.

## Demo script (60s screen recording on the Sprite)
1. `rewind demo` — bad fix FAILs verify, machine rewinds, app.py restored.
2. Real fix PASSes, kept.
3. GitHub whoami via connector — show no key/env on the Sprite.
4. Evidence chain valid.

## Founder steps remaining (exact)
1. Fly.io signup Free plan (emailresult94@gmail.com, NO card — ignore card upsell): https://fly.io — or approve agent-signup link+code when parent presents it.
2. Dashboard: org → Connectors → add GitHub connector, grant the Sprite access.
3. Approve exact X post text above + submit form before 2 Jan 2027 14:59 WIB.
