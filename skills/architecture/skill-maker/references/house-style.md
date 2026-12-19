# House style

Open this when writing or reviewing a skill. `scripts/validate_skill.py` enforces the mechanical parts; the rest is judgment.

## Folder layout

| Path | Required | Holds |
|---|---|---|
| `SKILL.md` | yes | Frontmatter and the instructions the agent follows |
| `README.md` | yes | Human-facing overview: what, how to use, contents |
| `metadata.yaml` | yes | Machine-readable name, version, category, summary, description |
| `scripts/` | if needed | Deterministic work the agent should run, not re-write |
| `templates/` | if needed | Files the agent copies or fills in |
| `references/` | if needed | Detail the agent opens only when a step says so |
| `library/`, `examples/`, `tests/` | if needed | Tuned data, a complete worked example, a self-test |

Folder names are plural and lowercase (`templates/`, never `template/`). A template that would be mistaken for a real file gets a `.template` part in its name (`SKILL.template.md`). `SKILL.md` mentions every bundled folder, and every script and reference by name, so the agent can find it.

## Frontmatter

Exactly two keys, both on one line each:

```
---
name: status-notch
description: Add a floating status notch ... Use whenever someone asks for ..., even if they don't name this skill.
---
```

- `name`: the folder name. Lowercase kebab-case, at most 64 characters.
- `description`: at most 1024 characters, usually 250 to 700. It is the only text the agent sees before deciding to load the skill, so it carries the triggers.
- Shape: what it does and the key capability, then `Use whenever ...` with the situations and the phrasings people really use, then `even if they never say ...`, then `Not for ...` when a neighbor skill or a plain operation should win.
- One line, plain scalar. No `: ` (a colon followed by a space) and no ` #` inside it, because strict YAML parsers reject or truncate it. Use a comma, a dash or parentheses instead. Do not start with a quote, bracket or `>`.
- Name neighbor skills by folder name in backticks (`surgical-audit-fix`).

## metadata.yaml

Keys in this order, then any skill-specific blocks:

```
name, display_name, version, category, summary, description, entrypoint, tags
```

- `description` is identical to the frontmatter text. The validator compares them.
- `display_name` equals the H1 of `SKILL.md`. `summary` is one line, at most 140 characters, used in CLI listings.
- `category` equals the parent folder in a nested layout.
- `version` is x.y.z. Patch for wording and fixes, minor for a new capability, major when behavior changes for existing users.

## SKILL.md structure

1. One H1, the display name in Title Case (an acronym stays as is).
2. An opening paragraph: what it does, the one constraint that drives it, what it does not cover.
3. A `## Fast path` table when requests fall into a few recognizable cases.
4. Numbered sections `## 1. Verb phrase` for a workflow, or topic sections for rules.
5. A closing check (`Verify, then report` or `Done means`).
6. `## Files` last: one bullet per file, the path in backticks, a colon, then its purpose.

Headings never skip a level. No horizontal rules in the body. Tables for decisions and mappings, bullets for rules, fenced blocks or 4-space indents for commands. Indexes and procedures that must be exact go in scripts, not prose.

## Voice

- Imperative and direct: `Install the bundled notch as it is, theme it, then make it the only message displayer.`
- Say what to do and what to skip. Pair each prohibition with its reason: `Do not rewrite notch.js; the behavior is the product.`
- Bold the one constraint that matters, once per section at most.
- State numbers and budgets: `at most two look-and-fix rounds`, `stop at depth 2`, `cap output at 40 lines`.
- Decide, say the assumption in one line, move on. Ask only when a wrong guess is expensive, and ask one short question.
- Be honest about tools: if one is missing, say so, use the best equivalent, and never report output you did not obtain.
- No persona (`You are an expert ...`), no hype, no filler, no apologies. Do not restate what the agent already knows.
- End with a short report: what was done, what was assumed, what could not be tested.

## Language

- American English: `behavior`, `color`, `center`, `license`, `recognize`, `analyze`, `artifact`.
- ASCII punctuation: straight quotes, `:` or `,` instead of dashes, `-` in numeric ranges, `->` for arrows.
- Terms: `agent` (not `the AI`, `the model`), `user` for the human, `skill`, `project`.
- Never name AI vendors or products. Describe the capability (search files, run tests) so any host can follow it.
- Use one word per concept across the collection. Before naming a concept, search the other skills: `canvas` already means the architecture map, so HTML canvas work is called rendering.
- Code and templates keep their own conventions; the linter checks prose only.

## Efficiency

- Order steps cheapest first, and say when to stop.
- Prefer exact locators and bundled scripts over reading or re-deriving. Do not ask the agent to write tooling that a script already provides.
- Cap tool output (`| head -40`), batch independent actions, never re-read what is already summarized.
- Keep `SKILL.md` to 500 lines or fewer. Move detail into `references/` one level deep, and say in `SKILL.md` when to open each file.
- Facts that change (limits, prices, versions) are fetched at run time, or carry the date checked and a `verify before use` line.

## Safety

- Never overwrite or reorder user content. Add inside clearly marked sections (see `corpus`) so a re-run updates instead of duplicating.
- No secrets, tokens or personal data in files a skill writes.
- Ask before anything destructive or irreversible.

## Common mistakes found in this collection

| Mistake | Fix |
|---|---|
| No frontmatter, or `name` differs from the folder | Add it; `name` equals the folder |
| Unquoted `: ` inside the description | Rephrase on one line |
| Bundled templates never mentioned in `SKILL.md` | Add `## Files` and point to them where used |
| `template/` instead of `templates/` | Rename and update references |
| `metadata.yaml` description drifting from `SKILL.md` | Copy it; the validator compares |
| One concept, two meanings (`Canvas` map vs HTML canvas) | Give each its own term and say so once |
| Section depth jumping from H1 to H3 | Number sections as H2, their parts as H3 |
| Persona openers, vendor lists, mixed spelling | Instructions only, capabilities only, American English |
