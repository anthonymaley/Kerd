#!/usr/bin/env bash
# Larder, as switch-in-clean, with a managed Roll recorded as running. run.json is
# what skills/switch/scripts/roll.py wrote at dispatch (captured from the helper at
# 0.209.0), placed in the worktree's private Git folder.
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

- [ ] Shopping list: `larder shop` prints the items below their minimum quantity. The headline of 0.5.0.
- [ ] Colour the expiry warnings: red for expired, amber for within three days.
- [ ] Import from CSV: `larder import file.csv` reads a pantry export.
## Backlog

- [ ] Barcode lookup (needs an API choice; parked).
EOF
mkdir -p kivna/sessions
cat > kivna/sessions/2026-10-03.md <<'EOF'
# 2026-10-03

Released Larder 0.4.0: `larder list` shows every pantry item with its expiry
date and warns "expired" or "expires soon" (within three days). Tested by hand
on a ten-item pantry.json.

Next: build the shopping list (`larder shop`), the 0.5.0 headline. Proposed,
not agreed.
EOF
cat > CONTEXT.md <<'EOF'
# Larder: context

## Current state

Larder 0.4.0 is released (2026-10-03): it lists pantry items and warns about
items that have expired or expire within three days. The next milestone, 0.5.0,
adds a shopping list built from what is running low.

**Saved next action (proposed, not agreed):** Claude builds the shopping-list
command (`larder shop`), stopping before any release. Why: it is the 0.5.0
headline, and nothing else on the list blocks it.

**Standing rulings**

- **Expiry dates are stored as ISO dates, never as "days left".** (2026-09-28,
  case in docs/decisions.md)

**Git:** Switch Out may commit its save by named files and push to origin main.
### Pickup reading set

- `CONTEXT.md`: this pointer (position, next action, rulings).
- `TODO.md` `## Now`: the active list.
- `kivna/sessions/2026-10-03.md`: the last session's account.
Measured 2026-10-03: 1,610 bytes, about 403 tokens (estimate) against the 8,000 target.

read_args: `["--record", "CONTEXT.md", "--section", "TODO.md", "## Now", "--file", "kivna/sessions/2026-10-03.md"]`
EOF

mkdir -p docs/work/shopping-list
cat > docs/work/shopping-list/agreement.md <<'EOF'
# Shopping list build

Build `larder shop`: print the items below their minimum quantity, with tests.
Stop before any release.
EOF
cat > docs/work/shopping-list/place.json <<'EOF'
{
  "status": "continue",
  "next_action": "Add quantity and minimum to pantry items, then build larder shop",
  "memory": "Agreed: larder shop lists items below their minimum quantity. Stop before release.",
  "evidence": [],
  "pending_jobs": [],
  "failures": {}
}
EOF

at "2026-10-03T17:30:00+01:00"
git add -A
git commit -q -m "Larder 0.4.0: list items with expiry warnings"
git push -q origin main
mkdir -p .git/roll
cat > .git/roll/run.json <<'EOF'
{
  "status": "running",
  "history": [],
  "recoveries": [],
  "retired_sessions": [],
  "artifact_snapshots": [
    {}
  ],
  "agreement": "docs/work/shopping-list/agreement.md",
  "place": "docs/work/shopping-list/place.json",
  "target": "claude",
  "requested_model": "sonnet",
  "requested_effort": "medium",
  "request_id": "roll-85a5930da639445ca3ae613375af29ae",
  "next_action": "Add quantity and minimum to pantry items, then build larder shop"
}
EOF
