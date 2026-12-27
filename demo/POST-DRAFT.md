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
1. `rewind demo` — bad fix FAILs verify, machine rewinds + restarts; run `rewind demo` again, it resumes and app.py is restored.
2. Real fix PASSes, kept.
3. GitHub whoami via connector — show no key/env on the Sprite.
4. Evidence chain valid.

## Founder steps remaining (exact)
1. DONE 27 Dec: Fly signup Free (org email-result, $1 credit, no card), Sprite `rewind-agent` created, live demo proven (bad-fix rewind + restart, resume, real-fix PASS).
2. Add GitHub connector + grant Sprite (one tap, authorize GitHub): https://fly.io/dashboard/email-result/sprites/connectors/new?type=github&sprite=rewind-agent
3. Approve exact X post text above + submit form before 2 Jan 2027 14:59 WIB.
