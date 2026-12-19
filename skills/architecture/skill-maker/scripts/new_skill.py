#!/usr/bin/env python3
"""Scaffold a new skill from the templates. Never overwrites. Stdlib only.

  new_skill.py NAME --description "..." [--title "Title"] [--summary "..."] [--category CAT] [--root DIR]

NAME is lowercase kebab-case. The description must pass the same checks as validate_skill.py
(single line, no ': ', trigger clause recommended). The root is the nearest folder named 'skills'
above this script unless --root is given. In a nested layout (category folders) --category is required.
Placeholders left in the files are marked `TODO`; validate_skill.py reports them as errors until replaced.
"""
import argparse, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import NAME_RE, MAX_NAME, MAX_DESC, MAX_SUMMARY, check_scalar, find_root, discover, read, parse_top_level, unquote

TPL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates")


def title_of(name):
    return " ".join(w.capitalize() for w in name.split("-"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--description", required=True)
    ap.add_argument("--title")
    ap.add_argument("--summary")
    ap.add_argument("--category")
    ap.add_argument("--root")
    a = ap.parse_args()

    if not NAME_RE.match(a.name) or len(a.name) > MAX_NAME:
        sys.exit(f"Invalid name '{a.name}': lowercase kebab-case, at most {MAX_NAME} chars.")
    probs = check_scalar(a.description, "description", MAX_DESC)
    if probs:
        sys.exit("Invalid description:\n  " + "\n  ".join(probs))
    root = os.path.abspath(a.root) if a.root else find_root()
    if not root or not os.path.isdir(root):
        sys.exit("Skills root not found. Pass --root DIR.")
    existing = discover(root)
    if any(os.path.basename(s) == a.name for s in existing):
        sys.exit(f"A skill named '{a.name}' already exists. Extend it instead of creating a competing one.")

    tops = [os.path.relpath(s, root).split(os.sep) for s in existing]
    nested = any(len(t) > 1 for t in tops)
    cats = sorted({t[0] for t in tops if len(t) > 1})
    if nested and not a.category:
        sys.exit("This root uses category folders. Pass --category (existing: " + ", ".join(cats) + ").")
    if a.category and not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", a.category):
        sys.exit("Category must be lowercase kebab-case.")
    if a.category and a.category not in cats:
        print(f"note: '{a.category}' is a new category; create one only when at least two skills will share it.")
    dest = os.path.join(root, a.category, a.name) if nested and a.category else os.path.join(root, a.name)
    if os.path.exists(dest):
        sys.exit(f"{dest} already exists; not overwriting.")

    title = a.title or title_of(a.name)
    summary = a.summary or (re.split(r"(?<=[.])\s", a.description)[0][:MAX_SUMMARY].rstrip(". ") + ".")
    sp = check_scalar(summary, "summary", MAX_SUMMARY)
    if sp:
        sys.exit("Invalid summary:\n  " + "\n  ".join(sp))
    vals = {"NAME": a.name, "TITLE": title, "DESCRIPTION": a.description, "SUMMARY": summary,
            "CATEGORY": a.category or "general"}

    os.makedirs(dest)
    for src, out in (("SKILL.template.md", "SKILL.md"), ("README.template.md", "README.md"),
                     ("metadata.template.yaml", "metadata.yaml")):
        t = read(os.path.join(TPL, src))
        for k, v in vals.items():
            t = t.replace("{{" + k + "}}", v)
        with open(os.path.join(dest, out), "w", encoding="utf-8") as f:
            f.write(t)
    print(f"created {dest}")
    print("next: replace every `TODO`, add bundled folders only if needed, then run")
    print(f"      python3 {os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'validate_skill.py'))} {dest}")


if __name__ == "__main__":
    main()
