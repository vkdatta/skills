# Corpus

Gives any project a **corpus**: a searchable memory of fixed issues, decisions, the user's tastes and project constraints, so each new agent session starts with what earlier sessions learned.

## What it does

When you ask an agent to add a corpus to a project and mention this skill, the agent will:

1. Check the project root for a folder named `corpus`.
   - Missing: creates it.
   - Already taken: asks you what to name the folder instead, then uses that name.
2. Create the structure:
   ```
   <name>/
   ├── fixed_issues_index.jsonl
   └── fixed_issues_ref/
       └── YYYY/MM/DD/DDMMYYYYHHMM.txt     (created later, one per work session)
   ```
3. Create `AGENTS.md` in the project root, or add a clearly marked section to the existing one, explaining what the corpus is and how to read and write it. Existing content is never removed.

## Use

Ask an agent, for example:

> Use the corpus skill to add a corpus to this project.

Later sessions follow `AGENTS.md`: search the index before working, and record the outcome afterwards. Entries are not only bugs. They also capture decisions, your tastes, and constraints. Sensitive information (passwords, keys, tokens, personal data) is never written.

## Entry format

Index line (one per entry):

```json
{"issue_id":"AB-161220261030-1","issue_category":"Input & Paste","issue_type":"Bug","issue":"Short plain description.","path":"corpus/fixed_issues_ref/2026/12/16/161220261030.txt"}
```

`issue_id` is `<PREFIX>-<DDMMYYYYHHMM>-<n>`, where `n` is the entry's number inside its file.

Body for a fix: ISSUE IN BRIEF, HOW DID YOU DEBUG, CAUSE, FIX (optional Lesson).
Body for a decision, taste or constraint: WHAT, CONTEXT, DECISION, WHY, EFFECT.

## Contents

| File | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows |
| `metadata.yaml` | Name, version, defaults, AGENTS.md markers |
| `templates/AGENTS_section.md` | Text added to AGENTS.md |
| `templates/issue_file.txt` | Body layout for a fix or change |
| `templates/note_file.txt` | Body layout for a decision, taste or constraint |
| `templates/index_line.jsonl` | Example index lines |
| `templates/vocabulary.md` | Starting categories and types |
| `scripts/validate_corpus.py` | Optional checker: index vs. entry files |

## Validation (optional)

```
python3 validate_corpus.py corpus
```

Errors (exit code 1): invalid JSON or missing fields in an index line, duplicate IDs, an ID or path that does not match its file name, missing entry files, entry blocks with no index line, files not in the index. Warnings: near-duplicate categories or types, and text that looks like a secret. Standard library only; run it from the project root.

## Updating

Running the skill again on a project that already has the markers `<!-- corpus:begin -->` and `<!-- corpus:end -->` in AGENTS.md replaces only the text between them.
