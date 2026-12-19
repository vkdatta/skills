---
name: skill-maker
description: Create a new skill, or revise an existing one, so it matches the house style of this skills collection (frontmatter, folder layout, voice, structure, metadata) and passes the bundled validator. Use whenever the user asks to make, write, add, port, convert, package or improve a skill, a SKILL.md, an agent instruction set or a reusable workflow for agents, or to check that skills are consistent, even if they never say "skill-maker".
---

# Skill Maker

A skill is a folder that teaches an agent one class of work. This skill makes new ones that read, behave and validate like the existing ones. **Scripts do the mechanical parts; spend your effort on the instructions.** Do not hand-write scaffolding, metadata or consistency checks: `scripts/new_skill.py` and `scripts/validate_skill.py` already do them.

## Fast path

| The request is... | Do this |
|---|---|
| a new skill from a topic or description | steps 1 to 7 |
| a workflow just done in this conversation, to be captured | step 1 from the conversation (what worked, what the user corrected), then 2 to 7 |
| a change to an existing skill | read it fully, edit in place following step 4, bump `version`, step 6 |
| loose notes, a prompt or a doctrine file to turn into a skill | keep its rules, restructure to the house layout, steps 3 to 7 |
| "are my skills consistent?" | `python3 scripts/validate_skill.py`, then fix what it reports |

Budget: one draft, validate, **at most two** revision rounds. If validation is clean and a realistic prompt works, stop.

## Commands (stdlib only, no network, run from this folder)

    python3 scripts/new_skill.py NAME --category CAT --description "..."   scaffold; never overwrites
    python3 scripts/validate_skill.py [PATH ...]                           check one skill or all (exit 1 on errors)
    python3 scripts/validate_skill.py --fix [PATH ...]                     rewrite spelling, dashes, quotes, arrows, then check
    python3 scripts/validate_skill.py --strict                             warnings fail too

## 1. Pin the skill down

Decide each of these, state them in a few lines, and ask only if a wrong guess is expensive:

1. **Name:** lowercase kebab-case, a noun phrase or verb-noun (`status-notch`, `icon-creation`). It is also the folder name.
2. **Scope:** the one class of work it covers, and what it must not cover.
3. **Triggers:** the situations and the exact phrasings that should load it, including ones that never name it.
4. **Overlap:** list the existing skills (`python3 scripts/validate_skill.py` prints them). If one already owns the area, extend it or cross-reference it by folder name. Never write a competing skill.
5. **Category:** an existing folder if one fits. Create a new category only when at least two skills will share it.

## 2. Pick an archetype and read its anchor

| Archetype | Use for | Read first |
|---|---|---|
| Install or port | dropping a bundled component into a project | `status-notch`, `split-slider` |
| Setup | a one-time project convention wired into files | `corpus` |
| Workflow | a method followed on a task | `surgical-audit-fix` |
| Generator | producing artifacts with bundled tooling | `icon-creation` |
| Doctrine | rules and budgets for a domain | `canvas` |

Read the anchor's `SKILL.md` to calibrate tone and size. Match its voice, not its content.

## 3. Scaffold

    python3 scripts/new_skill.py my-skill --category design --description "What it does. Use whenever ..., even if ..."

It creates `SKILL.md`, `README.md` and `metadata.yaml` from `templates/`, with name, title, category, summary and description filled in. Every placeholder it leaves is marked as a to-do in capitals and counts as a validation error until replaced.

## 4. Write SKILL.md

Follow `references/house-style.md` (open it now; it is short). The rules that matter most:

- **Description first.** It is the only text the agent sees before loading the skill. What it does, then `Use whenever ...` with real phrasings, then `even if they never say ...`, then `Not for ...` where a neighbor should win. One line, no colon followed by a space.
- **Lead with a fast path** (a table) when requests fall into a few cases, and state the budget and when to stop.
- **Imperative and specific.** Name the exact command, file or output. Say what to skip. Give each prohibition its reason.
- **Put exactness in code.** A procedure that must be exact is a script, not a paragraph.
- **Be honest about tools.** Say what to do when one is missing, and never report output that was not obtained.
- **Stay small.** 500 lines or fewer. Move detail into `references/` and say when to open each file.
- **Host-neutral and plain.** American English, ASCII punctuation, `agent` and `user`, no vendor names, no persona, no dates that will go stale.
- **Close with a check:** how to verify, a short report, and what done means.

## 5. Bundle only what earns its place

Add `scripts/`, `templates/`, `references/`, `library/`, `examples/` or `tests/` only when the skill needs them. Each bundled folder, script and reference is named in `SKILL.md`, in `## Files` and where it is used.

- Scripts: standard library only, no network, deterministic, capped output, a docstring that shows the usage, exit code 1 on failure. Do not ask the agent to rewrite what a script does.
- Templates: placeholders as `{{NAME}}`; a template that could be mistaken for a real file gets `.template` in its name.
- Anything a skill writes into a user's project must be idempotent and must never overwrite user content (see how `corpus` uses markers).
- Update `README.md` (what, use, contents) and `metadata.yaml` (copy the description exactly; `version` 1.0.0 for a new skill).

## 6. Validate

    python3 scripts/validate_skill.py PATH_TO_SKILL

Zero errors is required. Read each warning: fix it, or keep it only with a reason you can state. `--fix` handles spelling, dashes, quotes and arrows; everything else is yours.

## 7. Test on a realistic prompt

Write the one request a user would actually type, without the skill's name. Follow the skill as a fresh agent would, using only what the files say. Check that the description would have triggered it, that every step names a concrete action, and that nothing needed guessing. Fix the gaps (second round at most), then validate again.

## 8. Report

A few lines: the path, name and category, what triggers it, the files created, the validation result, and any assumption you made. Do not paste the skill back.

Done means: validator clean, a realistic prompt works, no placeholder left, no overlap with an existing skill, and nothing in the user's existing skills changed unless asked.

## Files

- `scripts/new_skill.py`: scaffold a skill from the templates
- `scripts/validate_skill.py`: check layout, frontmatter, metadata, references and style; `--fix` for mechanical issues
- `scripts/_common.py`: shared helpers for the scripts above
- `templates/SKILL.template.md`: skeleton of a skill's instructions
- `templates/README.template.md`: skeleton of the human-facing overview
- `templates/metadata.template.yaml`: skeleton of the metadata
- `references/house-style.md`: layout, frontmatter, metadata, voice, language, efficiency, common mistakes
- `README.md`: human-facing overview
- `metadata.yaml`: name, version, category, description
