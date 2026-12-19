# Surgical Audit & Fix

Cost-aware bug finding, fixing, refactoring and independent verification for any codebase, including very large ones. Tokens and time are the budget: the agent reads the named files plus a bounded dependency closure, asks tools instead of reasoning by hand, and edits surgically.

It merges three parts: a navigation map (`canvas_xd.md`, as in the `canvas` skill), a bug audit-and-fix pipeline (as in `bug-audit-and-fix`), and a web UI/UX path (as in `webapps-ui-ux-functionality-audit`). Those three remain available as the exhaustive, long-form variants.

## Use

Give your agent this skill and say: "Fix this bug" or "Audit the checkout flow". Mode A (targeted) is the default. A whole-repo audit only happens when you ask for one.

```bash
python3 scripts/symbols.py <repo> find NAME      # locate a definition
python3 scripts/closure.py <repo> a.ts --up 1 --down 1
python3 scripts/map_check.py <repo>              # is canvas_xd.md stale?
```

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | The instructions the agent follows |
| `scripts/symbols.py` | Find, outline, slice or trace to the exact lines to read |
| `scripts/closure.py` | Bounded upstream and downstream neighbors of named files |
| `scripts/scan_repo.py` | T0 and T1 skim of a repo with hard output caps |
| `scripts/map_check.py` | Mapped files changed or deleted since the map was synced |
| `references/web-ui.md` | Web UI/UX and functionality path |
| `references/rendering.md` | Canvas element and 2D/3D rendering path |
| `references/deep-checks.md` | Concurrency, error handling, lifecycle, performance, security |
| `references/map-format.md` | Format, example and sharding layout for `canvas_xd.md` |
| `references/report-template.md` | Layout of the final report |
| `metadata.yaml` | Name, version, category, description |

## Requirements

Python 3.8+, standard library only. `git` is needed for `map_check.py`.
