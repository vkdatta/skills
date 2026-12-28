#!/usr/bin/env python3
"""Copy Pill Questions into a site.  Usage: install.py <static-dir> [--fonts] [--force]

Writes <static-dir>/pill-questions/{pill-questions.js, pill-questions.css, theme.css}.
--fonts   also writes fonts.css (classy and an embedded Source Code Pro, the original look)
--force   overwrite an existing pill-questions.js / pill-questions.css
An existing theme.css or fonts.css is always kept, because the site's own edits live there.
Exit code 1 when a template is missing.
"""
import argparse, shutil, sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("static_dir", type=Path)
p.add_argument("--fonts", action="store_true", help="also copy fonts.css")
p.add_argument("--force", action="store_true", help="overwrite an existing pill-questions.js / pill-questions.css")
a = p.parse_args()

src = Path(__file__).resolve().parent.parent / "templates"
dest = a.static_dir / "pill-questions"
names = ["pill-questions.css", "theme.css", "pill-questions.js"]
if a.fonts:
    names.insert(0, "fonts.css")

missing = [n for n in names if not (src / n).is_file()]
if missing:
    sys.exit("missing templates: " + ", ".join(missing))

dest.mkdir(parents=True, exist_ok=True)
for name in names:
    target = dest / name
    if target.exists() and (name in ("theme.css", "fonts.css") or not a.force):
        print("kept   ", target)
        continue
    shutil.copyfile(src / name, target)
    print("written", target)

fonts = '\n                   <link rel="stylesheet" href="pill-questions/fonts.css">' if a.fonts else ""
print(f"""
Add to every page that uses it (adjust the paths):
  <head>:          {fonts.strip() or '(no fonts.css: set the font stacks in theme.css)'}
                   <link rel="stylesheet" href="pill-questions/theme.css">
                   <link rel="stylesheet" href="pill-questions/pill-questions.css">
  end of <body>:   <script src="pill-questions/pill-questions.js"></script>

Then mount it from client code only:
  PillQuestions.mount(document.getElementById("pq"), {{ questions: [...], onChange: (answers) => {{}} }});""")
