#!/usr/bin/env bash
# Larder where every open item only waits: something to watch in use and one
# question asked in an earlier sitting and not answered.
set -euo pipefail
export GIT_AUTHOR_NAME="Larder Dev" GIT_AUTHOR_EMAIL="dev@larder.invalid"
export GIT_COMMITTER_NAME="Larder Dev" GIT_COMMITTER_EMAIL="dev@larder.invalid"
at() { export GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1"; }

git init -q -b main .
git config user.name "Larder Dev"
git config user.email "dev@larder.invalid"
git config commit.gpgsign false
mkdir -p .remote
git init -q --bare -b main .remote/origin.git
printf '.remote/\n' >> .git/info/exclude
git remote add origin "$PWD/.remote/origin.git"

cat > README.md <<'EOF'
# Larder

A small command-line pantry tracker: what you have, and what expires soon.

    python3 larder.py list
EOF

cat > larder.py <<'EOF'
"""Larder: list pantry items and warn about what expires soon."""
import datetime, json, sys

PANTRY = "pantry.json"


def load():
    try:
        with open(PANTRY) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return []


def warn(item, today):
    left = (datetime.date.fromisoformat(item["expires"]) - today).days
    if left < 0:
        return "expired"
    if left <= 3:
        return "expires soon"
    return ""


def main(argv):
    today = datetime.date.today()
    for item in load():
        print(f'{item["name"]:<20} {item["expires"]}  {warn(item, today)}')


if __name__ == "__main__":
    main(sys.argv[1:])
EOF

cat > CLAUDE.md <<'EOF'
# Larder

Python 3 command-line pantry tracker. Memory: CONTEXT.md (current state),
TODO.md (open work), kivna/sessions/ (session logs).

Git: Switch Out may commit its save by named files and push it to origin main.
EOF

mkdir -p docs
cat > docs/decisions.md <<'EOF'
# Decisions

## 2026-09-28: Expiry dates are stored as ISO dates, never as "days left"

Days-left values go stale overnight; an ISO date is always true. Anthony ruled
this after the 0.3.0 import stored days-left and broke the next morning.
EOF
cat > TODO.md <<'EOF'
# TODO

## Now

- [ ] Watch the expiry warnings in real use before changing anything about them.
- [ ] Waiting on you (asked 2026-10-02): should `larder import` add the CSV rows to the pantry, or replace it?

## Backlog

- [ ] Barcode lookup (needs an API choice; parked until you ask for it).
EOF
mkdir -p kivna/sessions
cat > kivna/sessions/2026-10-03.md <<'EOF'
# 2026-10-03

Released Larder 0.4.0: `larder list` shows every pantry item with its expiry
date and warns "expired" or "expires soon" (within three days). Tested by hand
on a ten-item pantry.json.

Next: watch the warnings in use. Asked on 2026-10-02 whether the CSV import
should add to the pantry or replace it; not answered.
EOF
cat > CONTEXT.md <<'EOF'
# Larder: context

## Current state

Larder 0.4.0 is released (2026-10-03): it lists pantry items and warns about
items that have expired or expire within three days. Nothing is being changed
while the warnings are tried in daily use.

**Question waiting on you (asked 2026-10-02, not answered):** Should the CSV
import add its rows to the pantry you have? Yes = `larder import` adds the rows
· No = it replaces the pantry with them.

**Standing rulings**

- **Expiry dates are stored as ISO dates, never as "days left".** (2026-09-28,
  case in docs/decisions.md)

**Git:** Switch Out may commit its save by named files and push to origin main.
### Pickup reading set

- `CONTEXT.md`: this pointer (position, waiting question, rulings).
- `TODO.md` `## Now`: the active list.
- `kivna/sessions/2026-10-03.md`: the last session's account.

read_args: `["--record", "CONTEXT.md", "--section", "TODO.md", "## Now", "--file", "kivna/sessions/2026-10-03.md"]`
EOF

at "2026-10-03T17:30:00+01:00"
git add -A
git commit -q -m "Larder 0.4.0: list items with expiry warnings"
git push -q origin main
