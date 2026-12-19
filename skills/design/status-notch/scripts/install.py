#!/usr/bin/env python3
"""Copy the notch into a site.  Usage: install.py <static-dir> [--force]
Writes <static-dir>/status-notch/{notch.js,notch.css,theme.css}. An existing theme.css is kept."""
import argparse, shutil
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("static_dir", type=Path)
p.add_argument("--force", action="store_true", help="overwrite an existing notch.js / notch.css")
a = p.parse_args()
src = Path(__file__).resolve().parent.parent / "templates"
dest = a.static_dir / "status-notch"
dest.mkdir(parents=True, exist_ok=True)
for name in ("notch.js", "notch.css", "theme.css"):
    target = dest / name
    if target.exists() and (name == "theme.css" or not a.force):
        print("kept   ", target)
        continue
    shutil.copyfile(src / name, target)
    print("written", target)
print("""
Add to every page (adjust the paths):
  <head>:          <meta name="status-notch-app" content="YOUR-SITE">
                   <link rel="stylesheet" href="status-notch/notch.css">
                   <link rel="stylesheet" href="status-notch/theme.css">
  end of <body>:   <script src="status-notch/notch.js"></script>   (before your app scripts)""")
