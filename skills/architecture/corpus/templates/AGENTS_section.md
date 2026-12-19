<!-- corpus:begin -->
## Corpus (`{{CORPUS_DIR}}/`)

`{{CORPUS_DIR}}/` is this project's memory: fixed issues, decisions, the user's tastes, and the constraints that hold the project together. It is how one agent session passes knowledge to the next.

```
{{CORPUS_DIR}}/
├── fixed_issues_index.jsonl            one JSON line per entry (search here first)
└── fixed_issues_ref/YYYY/MM/DD/DDMMYYYYHHMM.txt   full write-up, one file per work session
```

### Before you work

1. Search the index for words related to the task, for example `grep -i "keyword" {{CORPUS_DIR}}/fixed_issues_index.jsonl`.
2. Open only the entries that match, using the `path` field. Do not read the whole corpus.
3. Respect what you find: do not undo a recorded decision, repeat a failed approach, or ignore a recorded preference. If you must go against one, say so to the user first.

### After you work

Record each of these as an entry. Not only bugs:

- bugs, regressions, platform problems, performance work, and how they were fixed
- enhancements and refactors, and why
- decisions: what was chosen, what was rejected, why
- the user's tastes and preferences (naming, wording, look, behavior)
- project constraints and rules, lessons learned, things tried that did not work

Skip trivial edits (typos, formatting) unless they carry a lesson.

**Never write sensitive information**: passwords, API keys, tokens, private keys, connection strings, URLs containing credentials, personal or customer data, financial or health details. Use `<redacted>` or describe it in words. If unsure, leave it out.

### How to write an entry

1. Get the time with the `date` command (local time). Make or reuse the file `{{CORPUS_DIR}}/fixed_issues_ref/YYYY/MM/DD/DDMMYYYYHHMM.txt`. One file per work session; several entries go in the same file, numbered `1.`, `2.`, ...
2. Body for a fix or change:
   ```
   1. ISSUE IN BRIEF
   what the user saw or wanted
   1. HOW DID YOU DEBUG
   what you read, ran and measured, and what you did not verify
   1. CAUSE
   the root cause
   1. FIX
   files and functions changed. Optional: Lesson: one sentence
   ```
   Body for a decision, taste or constraint: `WHAT`, `CONTEXT`, `DECISION`, `WHY`, `EFFECT` (same numbering).
3. Append one line to `{{CORPUS_DIR}}/fixed_issues_index.jsonl`, valid JSON on a single line:
   ```
   {"issue_id":"{{ID_PREFIX}}-DDMMYYYYHHMM-1","issue_category":"...","issue_type":"...","issue":"one to three plain sentences","path":"{{CORPUS_DIR}}/fixed_issues_ref/YYYY/MM/DD/DDMMYYYYHHMM.txt"}
   ```
   `issue_id` ends with the entry's number in its file. Reuse existing `issue_category` and `issue_type` values from the index before creating new ones. Typical types: Bug, Regression, Enhancement, UX Change, Refactor, Performance, Platform Bug, Decision, Preference, Constraint, Not Reproduced.
4. Write the body and the index line in the same step so they never drift apart.
5. Do not edit old entries to change history. If one was wrong, add a new entry that names the old `issue_id`.
<!-- corpus:end -->
