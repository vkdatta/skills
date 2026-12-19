---
name: corpus
description: Set up a "corpus" in a project (a searchable memory of fixed issues, decisions, user tastes and constraints) kept as fixed_issues_index.jsonl plus one dated write-up per work session, and wired into the project's AGENTS.md so every future agent reads it before working and writes to it after. Use whenever the user asks to add, include, create or install a corpus, a fixed-issues log, a bug/decision log, project memory or project notes for agents, or refers to this skill by name, even if they do not say "corpus" exactly.
---

# Corpus

A corpus is the project's long-term memory for agents. It records what broke and why, what was decided, what the user prefers, and which constraints hold the project together, so the next agent does not repeat old mistakes or undo old decisions.

This skill only does the **setup**. Day-to-day reading and writing is done by later agents, following the section this skill adds to `AGENTS.md`.

Follow the steps in order. Do not skip step 1 or step 2.

## 1. Decide the folder name

1. Look in the **project root** for a folder named `corpus`.
2. **No such folder:** create `corpus/` and continue with `CORPUS_DIR = corpus`.
3. **A `corpus` folder already exists:** stop and ask the user, in one short message:
   "A `corpus` folder already exists in this project. What name should I use for the folder that holds the fixed issues?"
   Wait for the answer. Do not assume the existing folder is the same thing, do not merge into it, and do not rename or touch it. If the user names another folder that also exists, ask again.
4. Whatever the final name is, call it `CORPUS_DIR` from here on. Use it everywhere: folder, paths in the index, and the AGENTS.md section.

Also pick `ID_PREFIX`: 2 to 4 uppercase letters from the project name (e.g. "bashbasicsbyvk" gives `BB`). Tell the user which one you chose; change it only if they object.

## 2. Create the structure

```
<CORPUS_DIR>/
├── fixed_issues_index.jsonl        (empty file)
└── fixed_issues_ref/               (empty folder; add a .gitkeep if the project uses git)
```

Entry files are created later, by whoever fixes the next issue, at `fixed_issues_ref/YYYY/MM/DD/DDMMYYYYHHMM.txt`. Do not invent a first entry just to fill the folder. The one exception: if the user asks you to record something right now (a decision, a taste, a fix you just made), write it using the rules in step 4.

## 3. Create or edit AGENTS.md

AGENTS.md lives in the project root.

1. Read `templates/AGENTS_section.md` from this skill.
2. Replace `{{CORPUS_DIR}}` and `{{ID_PREFIX}}` with the chosen values.
3. **No AGENTS.md:** create it with a one-line title (`# AGENTS.md`) followed by the section.
4. **AGENTS.md exists:** keep everything already in it, and add the section at the end. Never delete, reorder or rewrite the user's existing content.
5. **The markers `<!-- corpus:begin -->` / `<!-- corpus:end -->` are already in the file:** replace only what sits between them (this is an update, not a second copy).
6. If the project also uses `CLAUDE.md` or similar that points at AGENTS.md, leave it alone. If it has its own rules instead and no AGENTS.md, still create AGENTS.md, and tell the user.

The section tells future agents: what the corpus is, where it is, to search it before working, what to record after working (not only bugs), the entry format, and what must never be written.

## 4. Rules for writing entries (used now if asked, and by every later agent)

**What belongs in the corpus.** Anything that holds the project together:

- bugs, regressions, platform quirks, performance problems, and how they were fixed
- enhancements and refactors, and why they were done
- **decisions** (what was chosen, what was rejected, why)
- **user tastes and preferences** (naming, look and feel, wording, behavior they like or dislike)
- constraints and rules of the project (no external dependency, size limits, supported platforms)
- lessons learned, and things that were tried and did not work, including "not reproduced"

**What never belongs.** No sensitive information: passwords, API keys, tokens, private keys, connection strings, session cookies, URLs that embed credentials, personal data (emails, phone numbers, addresses, ID numbers), customer data, financial or health details. If the source text contains such a thing, write `<redacted>` or describe it in words ("an API key in the config"). If unsure, leave it out.

**One file per work session.** Path: `<CORPUS_DIR>/fixed_issues_ref/YYYY/MM/DD/DDMMYYYYHHMM.txt`, using local time from the `date` command (never guessed). One file may hold several entries, numbered `1.`, `2.`, and so on.

**Each entry has an index line and a body.**

- Body for a fix or change: use `templates/issue_file.txt` (ISSUE IN BRIEF, HOW DID YOU DEBUG, CAUSE, FIX, optional Lesson).
- Body for a decision, taste or constraint: use `templates/note_file.txt` (WHAT, CONTEXT, DECISION, WHY, EFFECT).
- Index line: one line of JSON appended to `fixed_issues_index.jsonl`, shaped like `templates/index_line.jsonl`:
  `issue_id` = `<ID_PREFIX>-<DDMMYYYYHHMM>-<n>` (n is the entry's number in its file), `issue_category`, `issue_type`, `issue` (one to three plain sentences), `path`.
- Reuse existing `issue_category` and `issue_type` values from the index before inventing new ones. `templates/vocabulary.md` has the starting lists.
- Write the body file and the index line in the same step, so they never drift apart. Index lines must be valid JSON on a single line (escape quotes and newlines).
- Never rewrite old entries to change history. If an old entry was wrong, add a new entry that says so and links the old issue_id. Follow-ups within the same session go in the same file as a "Follow-up" paragraph.
- Be honest in HOW DID YOU DEBUG: say what was measured, and what was not (for example "not tested on a real device").

## 5. Optional validation

`scripts/validate_corpus.py` checks that the index and the entry files agree. Copy it into the project only if the user wants it (suggested place: `<CORPUS_DIR>/validate_corpus.py`); otherwise run it from the skill folder. Run it after writing entries:

```
python3 validate_corpus.py <CORPUS_DIR>
```

Errors (exit code 1): invalid JSON or missing fields in an index line, duplicate `issue_id`, id timestamp or path not matching the file name, missing entry file, an entry block with no index line (or the reverse), entry files that are not in the index. Warnings (exit code 0): near-duplicate categories or types (for example "Bug" and "Bug Fix"), and text that looks like a secret (keys, tokens, passwords, URLs with credentials). Fix errors before finishing; check warnings and redact anything real. It uses only the Python standard library.

If the user asked for the validation step to be part of the workflow, add this line at the end of the "After you work" part of the AGENTS.md section: `Run python3 {{CORPUS_DIR}}/validate_corpus.py {{CORPUS_DIR}} and fix any errors before you finish.`

## 6. Report to the user

Finish with a short summary: the folder name used, the ID prefix, whether AGENTS.md was created or edited, and that nothing existing was removed. Do not paste the whole AGENTS.md section back.

## Files

- `templates/AGENTS_section.md`: the text to put in AGENTS.md
- `templates/issue_file.txt`: body layout for a fix or change
- `templates/note_file.txt`: body layout for a decision, taste or constraint
- `templates/index_line.jsonl`: example index lines
- `templates/vocabulary.md`: starting categories and types
- `scripts/validate_corpus.py`: optional checker for index and entry files
- `README.md`: human-facing overview
- `metadata.yaml`: name, version, defaults, markers
