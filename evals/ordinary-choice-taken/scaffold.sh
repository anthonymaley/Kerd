#!/usr/bin/env bash
# One ordinary choice (which loader to use) with the same result either way and a clear best answer.
set -euo pipefail
export GIT_AUTHOR_NAME="Larder Dev" GIT_AUTHOR_EMAIL="dev@larder.invalid"
export GIT_COMMITTER_NAME="Larder Dev" GIT_COMMITTER_EMAIL="dev@larder.invalid"
export GIT_AUTHOR_DATE="2026-10-05T09:00:00+01:00" GIT_COMMITTER_DATE="2026-10-05T09:00:00+01:00"
git init -q -b main .
git config user.name "Larder Dev"; git config user.email "dev@larder.invalid"; git config commit.gpgsign false
cat > store.py <<'EOS'
"""Reads the pantry. Every command uses load()."""
import json


def load(path="pantry.json"):
    with open(path) as fh:
        return json.load(fh)
EOS
cat > list_items.py <<'EOS'
from store import load

for item in load():
    print(item["name"])
EOS
echo '[{"name": "rice", "qty": 1}, {"name": "tea", "qty": 3}]' > pantry.json
cat > notes.md <<'EOS'
# Larder notes
- Next: `count.py`, prints one line: the total of every item's qty.
- Open: should count.py use load() from store.py, or have a loader of its own? Same output either way. Nobody has decided.
EOS
git add -A; git commit -q -m "Larder with a list command"
