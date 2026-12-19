#!/usr/bin/env python3
"""Check skills against the house layout and style. Stdlib only, no network.

  validate_skill.py                      every skill under the skills root (found from this script)
  validate_skill.py PATH [PATH ...]      skill folders, or a root that contains skills
  validate_skill.py --strict             warnings fail too
  validate_skill.py --fix [PATH ...]     rewrite mechanical style issues (spelling, dashes, quotes, arrows) first

Errors (exit 1): missing files, bad or mismatched frontmatter/metadata, unclosed or multi-line
descriptions, H1 problems, skipped heading levels, dangling or unmentioned bundled paths,
singular folder names, unfinished markers, broken JSON or Python, duplicate names.
Warnings (exit 0): style (spelling, punctuation, tone, terms), README shape, size, unmentioned files.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import *  # noqa: F401,F403

PATH_RE = re.compile(r"`((?:templates|scripts|references|library|examples|tests)/[A-Za-z0-9_./\-]*[A-Za-z0-9_])`")


def md_files(skill):
    for dp, dns, fns in os.walk(skill):
        parts = [x for x in os.path.relpath(dp, skill).split(os.sep) if x != "."]
        if parts and (parts[0] in ("library", "examples", "tests") or any(x.startswith(".") for x in parts)):
            dns[:] = []
            continue
        for f in sorted(fns):
            if f.endswith(".md") and not f.endswith(".template.md"):
                yield os.path.join(dp, f)


def check_skill(skill, root, seen_names):
    errs, warns = [], []
    name = os.path.basename(skill)
    E = lambda m: errs.append(m)
    W = lambda m: warns.append(m)

    for req in ("SKILL.md", "README.md", "metadata.yaml"):
        if not os.path.isfile(os.path.join(skill, req)):
            E(f"missing {req}")
    skill_md = os.path.join(skill, "SKILL.md")
    text = read(skill_md) if os.path.isfile(skill_md) else ""

    # frontmatter
    fm, ferr, body_line = parse_frontmatter(text)
    desc = ""
    if ferr:
        E(f"SKILL.md: {ferr}")
    else:
        data, cont = fm
        extra = [k for k in data if k not in ("name", "description")]
        if extra:
            W(f"SKILL.md: extra frontmatter keys {extra} (hosts only guarantee name and description)")
        if data.get("name") is None:
            E("SKILL.md: frontmatter has no name")
        else:
            n = unquote(data["name"])
            if not NAME_RE.match(n) or len(n) > MAX_NAME:
                E(f"SKILL.md: name '{n}' must be lowercase kebab-case, at most {MAX_NAME} chars")
            if n != name:
                E(f"SKILL.md: name '{n}' does not match folder '{name}'")
            if n in seen_names:
                E(f"duplicate skill name '{n}' (also {seen_names[n]})")
            seen_names.setdefault(n, skill)
        if "description" not in data:
            E("SKILL.md: frontmatter has no description")
        else:
            if "description" in cont:
                E("SKILL.md: description must be a single line")
            for p in check_scalar(data["description"], "description", MAX_DESC):
                E(f"SKILL.md: {p}")
            desc = unquote(data["description"])
            if not re.search(r"\bUse (whenever|when|for)\b", desc):
                W("SKILL.md: description has no 'Use when/whenever ...' trigger clause")

    # headings
    hs = headings(text)
    h1 = [h for h in hs if h[1] == 1]
    if len(h1) != 1:
        E(f"SKILL.md: needs exactly one H1, found {len(h1)}")
    prev = 0
    for n, lvl, t in hs:
        if prev and lvl - prev > 1:
            E(f"SKILL.md:{n}: heading level jumps from H{prev} to H{lvl} ('{t}')")
        prev = lvl
    lines = text.count("\n") + 1 if text else 0
    if lines > MAX_LINES:
        W(f"SKILL.md: {lines} lines (aim for {MAX_LINES} or fewer; move detail into references/)")

    # metadata
    meta_path = os.path.join(skill, "metadata.yaml")
    display = h1[0][2] if len(h1) == 1 else None
    if os.path.isfile(meta_path):
        mtext = read(meta_path)
        meta = parse_top_level(mtext)
        for k in REQUIRED_META:
            if k not in meta:
                E(f"metadata.yaml: missing '{k}'")
        if meta.get("name") and unquote(meta["name"]) != name:
            E(f"metadata.yaml: name '{meta['name']}' does not match folder '{name}'")
        if meta.get("version") and not SEMVER_RE.match(unquote(meta["version"])):
            E(f"metadata.yaml: version '{meta['version']}' is not x.y.z")
        if meta.get("entrypoint") and unquote(meta["entrypoint"]) != "SKILL.md":
            E("metadata.yaml: entrypoint must be SKILL.md")
        if meta.get("description") is not None and desc and unquote(meta["description"]) != desc:
            E("metadata.yaml: description differs from SKILL.md (keep them identical)")
        for k, lim in (("description", MAX_DESC), ("summary", MAX_SUMMARY), ("display_name", 80)):
            if k in meta:
                for p in check_scalar(meta[k], f"metadata.yaml {k}", lim):
                    E(p)
        if display and meta.get("display_name") and unquote(meta["display_name"]) != display:
            E(f"metadata.yaml: display_name '{meta['display_name']}' differs from the H1 '{display}'")
        rel = os.path.relpath(skill, root).split(os.sep)
        top = rel[0] if len(rel) > 1 else None
        if top and meta.get("category") and unquote(meta["category"]) != top:
            E(f"metadata.yaml: category '{meta['category']}' differs from its top-level folder '{top}'")
        try:
            import yaml  # optional extra check
            yaml.safe_load(mtext)
        except ImportError:
            pass
        except Exception as e:
            E(f"metadata.yaml: invalid YAML ({str(e).splitlines()[0]})")

    # bundled folders
    present = [d for d in sorted(os.listdir(skill)) if os.path.isdir(os.path.join(skill, d)) and not d.startswith(".")]
    for d in present:
        if d in WRONG_DIRS:
            E(f"folder '{d}/' should be '{WRONG_DIRS[d]}/'")
        elif d in BUNDLED_DIRS and f"{d}/" not in text:
            E(f"SKILL.md never mentions the bundled folder {d}/ (agents will not find it)")
    for ref in sorted(set(PATH_RE.findall(text))):
        if any(c in ref for c in "{}*<>") or re.search(r"(^|/)(NAME|name)\b", ref):
            continue
        if not os.path.exists(os.path.join(skill, ref.rstrip("/"))):
            E(f"SKILL.md references missing path {ref}")
    for d in ("scripts", "references"):
        dp = os.path.join(skill, d)
        if os.path.isdir(dp):
            for f in sorted(os.listdir(dp)):
                if f.startswith(("_", ".")) or f == "__pycache__":
                    continue
                if f"{d}/{f}" not in text and f not in text:
                    W(f"SKILL.md does not mention {d}/{f}")
    if present and not re.search(r"^## Files\b", text, re.M):
        W("SKILL.md has bundled folders but no '## Files' section")

    # data files
    for dp, dns, fns in os.walk(skill):
        dns[:] = [d for d in dns if not d.startswith(".") and d != "__pycache__"]
        for f in fns:
            p = os.path.join(dp, f); rel = os.path.relpath(p, skill)
            try:
                if f.endswith(".json"):
                    json.loads(read(p))
                elif f.endswith(".jsonl"):
                    for i, l in enumerate(read(p).split("\n"), 1):
                        if l.strip():
                            json.loads(l)
                elif f.endswith(".py"):
                    compile(read(p), p, "exec")
            except Exception as e:
                E(f"{rel}: {str(e).splitlines()[0][:120]}")

    # README shape
    readme = os.path.join(skill, "README.md")
    if os.path.isfile(readme):
        rt = read(readme); rh = headings(rt)
        r1 = [h for h in rh if h[1] == 1]
        if len(r1) != 1 or (display and r1[0][2] != display):
            W(f"README.md: H1 should be the display name '{display}'")
        titles = [h[2] for h in rh if h[1] == 2]
        for need in ("Use", "Contents"):
            if need not in titles:
                W(f"README.md: no '## {need}' section")

    # style lint
    for p in md_files(skill):
        rel = os.path.relpath(p, skill)
        t = read(p)
        _, _, start = parse_frontmatter(t) if t.startswith("---") else (None, None, 0)
        for n, msg in style_issues(t, start):
            (E if "TODO" in msg else W)(f"{rel}:{n}: {msg}")
    return errs, warns


def fix_file(path):
    t = read(path)
    start = 0
    if t.startswith("---"):
        _, _, start = parse_frontmatter(t)
    lines, code, out = t.split("\n"), False, []
    uk = re.compile(r"\b(" + "|".join(sorted(UK_US, key=len, reverse=True)) + r")\b", re.I)
    def sub(m):
        w, us = m.group(0), UK_US[m.group(0).lower()]
        return us.upper() if w.isupper() else (us[0].upper() + us[1:] if w[0].isupper() else us)
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            code = not code; out.append(line); continue
        if code or i <= start:
            out.append(line); continue
        parts = re.split(r"(`[^`]*`)", line)
        for j in range(0, len(parts), 2):
            s = uk.sub(sub, parts[j])
            s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'").replace("\u2018", "'")
            s = s.replace("\u2192", "->")
            s = re.sub(r"(\d)\u2013(\d)", r"\1-\2", s)
            if line.startswith("#"):
                s = s.replace(" \u2014 ", ": ")
            parts[j] = s
        out.append("".join(parts))
    new = "\n".join(out)
    if new != t:
        open(path, "w", encoding="utf-8").write(new)
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--strict", action="store_true", help="warnings fail too")
    ap.add_argument("--fix", action="store_true", help="rewrite mechanical style issues first")
    a = ap.parse_args()

    root = find_root()
    targets = []
    for p in (a.paths or ([root] if root else [])):
        p = os.path.abspath(p)
        targets += [p] if os.path.isfile(os.path.join(p, "SKILL.md")) else discover(p)
    if not targets:
        print("No skills found. Pass a skill folder or a folder that contains skills."); return 2
    if root is None:
        root = os.path.dirname(targets[0])

    if a.fix:
        for s in targets:
            for p in md_files(s):
                if fix_file(p):
                    print(f"fixed  {os.path.relpath(p, os.path.dirname(s))}")

    seen, bad, nerr, nwarn = {}, 0, 0, 0
    for s in targets:
        errs, warns = check_skill(s, root, seen)
        nerr += len(errs); nwarn += len(warns)
        status = "FAIL" if errs or (a.strict and warns) else "ok  "
        bad += status == "FAIL"
        print(f"{status} {os.path.basename(s)}  ({len(errs)} errors, {len(warns)} warnings)")
        for m in errs:
            print(f"     ERROR {m}")
        for m in warns:
            print(f"     warn  {m}")
    print(f"\n{len(targets)} skills, {nerr} errors, {nwarn} warnings")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
