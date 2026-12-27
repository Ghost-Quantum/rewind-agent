#!/bin/sh
# Run INSIDE the Sprite after: Fly signup (Free, no card) + GitHub connector
# added in dashboard (org > Connectors) and granted to this Sprite.
set -eu
cd "$(dirname "$0")/.."
pip install -q .
echo "== connector discovery (key stays off-Sprite) =="
sprite-env connectors find github || true
echo "== demo: bad fix rewinds, real fix kept, GitHub via connector =="
rewind demo
echo "== serve =="
echo "rewind serve --port 8080"
