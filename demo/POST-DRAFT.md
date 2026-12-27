# Hack-mas demo post — FINAL, DO NOT POST without founder exact-text approval

## X post exact text (271/280 X-counted; attach demo screen recording if available)
My Hack-mas agent lives on a @flydotio Sprite and can undo itself: it checkpoints its own machine before risky work, verifies independently, and rewinds the whole Sprite on failure. GitHub via Sprites connector — the key never enters the Sprite.

https://github.com/Ghost-Quantum/rewind-agent

## Submission form fields (exact)
- Code: https://github.com/Ghost-Quantum/rewind-agent
- Demo: <X post URL, filled after founder-approved posting>
- Description: Rewind is a personal agent on a Fly.io Sprite that checkpoints itself before risky work, verifies independently, and rolls the whole Sprite back on failure or without approval, with a hash-chained evidence log. It calls GitHub through a Sprites connector gateway, so the credential never enters the Sprite and requests carry no Authorization header. Verified live 27 Dec 2026 on Sprite rewind-agent (org email-result): bad-fix rewind with full machine restart, resume, real-fix PASS, connector whoami Ghost-Quantum, evidence chain valid.

## Demo script (60s screen recording on the Sprite)
1. `rewind whoami` — GitHub identity via connector gateway, no auth header, no key in env.
2. `rewind demo` — bad fix FAILs verify, machine rewinds + restarts (session drops).
3. `rewind demo` again — resumes, app.py restored, real fix PASSes and is kept.
4. Evidence chain valid.

## Founder steps remaining (exact)
1. DONE 27 Dec: Fly signup Free (org email-result, $1 credit, no card), Sprite `rewind-agent` created, GitHub connector authorized + granted, full live demo proven including connector whoami.
2. Approve exact X post text above (one tap) → pasukan posts via @Ghost_QuantumAI, captures URL.
3. Approve submit → pasukan submits form with fields above before 2 Jan 2027 14:59 WIB.
