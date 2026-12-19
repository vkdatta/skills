# Skill Maker

Guides an agent to create or revise a skill so it matches the tune and tone of the others in this collection: same layout, frontmatter, metadata, voice and structure, with the mechanical parts done by script.

## Use

Give your agent this skill and say: "Make a skill that does X" or "Check that my skills are consistent".

```bash
python3 scripts/new_skill.py my-skill --category design --description "What it does. Use whenever ..., even if ..."
python3 scripts/validate_skill.py            # every skill under the skills folder
python3 scripts/validate_skill.py --fix PATH # fix spelling, dashes, quotes, arrows, then check
```

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | The instructions the agent follows |
| `scripts/new_skill.py` | Scaffold a skill from the templates; never overwrites |
| `scripts/validate_skill.py` | Layout, frontmatter, metadata, reference and style checks |
| `scripts/_common.py` | Shared helpers |
| `templates/` | Skeletons for `SKILL.md`, `README.md` and `metadata.yaml` |
| `references/house-style.md` | The full style guide |
| `metadata.yaml` | Name, version, category, description |

## What the validator checks

Errors (exit 1): missing files, frontmatter or metadata that is absent, invalid or inconsistent, name not matching the folder, description not on one line or containing a colon followed by a space, H1 problems, skipped heading levels, bundled folders or paths that `SKILL.md` does not mention or that do not exist, singular folder names, placeholders left unfinished, broken JSON or Python, duplicate names.

Warnings: British spelling, non-ASCII dashes, quotes and arrows, persona openers, `the AI`, vendor names, missing trigger clause, README shape, files over 500 lines, unmentioned scripts and references.

## Requirements

Python 3.8+, standard library only.
