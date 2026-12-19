#!/usr/bin/env python3
"""Validate a corpus folder: index lines vs. entry files. Standard library only.

Usage:
    python3 validate_corpus.py [CORPUS_DIR]      (default: ./corpus)

Errors  (exit code 1): the index and the files disagree, or a line is unusable.
Warnings (exit code 0): style drift or possible sensitive text; worth a look.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

REQUIRED = ("issue_id", "issue_category", "issue_type", "issue", "path")
ID_RE = re.compile(r"^([A-Z]{2,4})-(\d{12})-(\d+)$")
BLOCK_RE = re.compile(r"^(\d+)\. [A-Z]")
SENSITIVE = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key id"),
    (re.compile(r"\b(ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}"), "GitHub token"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}"), "API secret key"),
    (re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\s*[=:]\s*[^\s<]{6,}"), "credential assignment"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}"), "bearer token"),
    (re.compile(r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"), "URL with credentials"),
]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def main():
    corpus = Path(sys.argv[1] if len(sys.argv) > 1 else "corpus").resolve()
    index = corpus / "fixed_issues_index.jsonl"
    ref = corpus / "fixed_issues_ref"
    root = corpus.parent
    errors, warnings = [], []
    if not index.is_file():
        sys.exit(f"ERROR: {index} not found")
    if not ref.is_dir():
        errors.append(f"folder missing: {ref}")

    entries = []
    for ln, line in enumerate(index.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"index line {ln}: invalid JSON ({e.msg})")
            continue
        if not isinstance(row, dict):
            errors.append(f"index line {ln}: not a JSON object")
            continue
        missing = [k for k in REQUIRED if not row.get(k)]
        if missing:
            who = row.get("issue_id") or row.get("id") or "?"
            extra = sorted(set(row) - set(REQUIRED))
            hint = f" (has non-standard fields: {', '.join(extra)})" if extra else ""
            errors.append(f"index line {ln} [{who}]: missing {', '.join(missing)}{hint}")
            continue
        entries.append((ln, row))

    seen, by_file = {}, defaultdict(list)
    for ln, r in entries:
        iid, path = r["issue_id"], r["path"]
        if iid in seen:
            errors.append(f"index line {ln}: duplicate issue_id {iid} (first on line {seen[iid]})")
        seen[iid] = ln
        m = ID_RE.match(iid)
        if not m:
            errors.append(f"index line {ln}: issue_id {iid!r} is not PREFIX-DDMMYYYYHHMM-n")
            continue
        stamp, n = m.group(2), int(m.group(3))
        p = Path(path)
        if p.stem != stamp:
            errors.append(f"{iid}: id timestamp {stamp} does not match file name {p.name}")
        d, mo, y = stamp[0:2], stamp[2:4], stamp[4:8]
        want = f"{corpus.name}/fixed_issues_ref/{y}/{mo}/{d}/{stamp}.txt"
        if path != want:
            errors.append(f"{iid}: path should be {want} (found {path})")
        by_file[path].append((iid, n))

    nums_in_file = {}
    for path, items in by_file.items():
        f = root / path
        if not f.is_file():
            errors.append(f"{items[0][0]}: file not found: {path}")
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        nums = {int(m.group(1)) for l in text.splitlines() if (m := BLOCK_RE.match(l))}
        nums_in_file[path] = nums
        for iid, n in items:
            if nums and n not in nums:
                errors.append(f"{iid}: file has no block numbered {n} (blocks: {sorted(nums)})")
            if not nums:
                warnings.append(f"{iid}: file has no numbered blocks like '1. ISSUE IN BRIEF'")
        listed = {n for _, n in items}
        for n in sorted(nums - listed):
            errors.append(f"{path}: block {n} has no index line")

    if ref.is_dir():
        indexed = {str(root / p) for p in by_file}
        for f in sorted(ref.rglob("*.txt")):
            if str(f) not in indexed:
                errors.append(f"entry file not in index: {f.relative_to(root)}")
            text = f.read_text(encoding="utf-8", errors="replace")
            for rx, label in SENSITIVE:
                if rx.search(text):
                    warnings.append(f"{f.relative_to(root)}: possible {label}; check and redact")
    for ln, r in entries:
        blob = " ".join(str(v) for v in r.values())
        for rx, label in SENSITIVE:
            if rx.search(blob):
                warnings.append(f"index line {ln}: possible {label}; check and redact")

    for field in ("issue_category", "issue_type"):
        vals = sorted({r[field] for _, r in entries})
        for i, a in enumerate(vals):
            for b in vals[i + 1:]:
                na, nb = norm(a), norm(b)
                if na == nb or (na.startswith(nb) or nb.startswith(na)):
                    warnings.append(f"{field}: {a!r} and {b!r} look like near-duplicates")

    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    nfiles = len(by_file)
    print(f"\n{len(entries)} index entries, {nfiles} entry files, "
          f"{len(errors)} error(s), {len(warnings)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
