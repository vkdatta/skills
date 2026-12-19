#!/usr/bin/env python3
"""Find message displayers that should be moved to the notch.  Usage: audit.py <source-dir>
Exit code 1 while REPLACE items remain. It is a text search: read each hit, and also look through the UI yourself."""
import re, sys
from pathlib import Path

SKIP = {"node_modules", ".git", "dist", "build", "vendor", ".next", "coverage", "status-notch"}
EXT = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro", ".html", ".css", ".scss", ".php", ".erb", ".json"}
REPLACE = {
    "browser alert": r"(?<![\w.$])alert\s*\(|window\.alert\b",
    "browser notification": r"\bnew\s+Notification\b|Notification\.requestPermission|\.showNotification\s*\(",
    "toast library": r"""["'/](react-toastify|react-hot-toast|sonner|notistack|toastify-js|toastr|sweetalert2?|noty|notyf|vue-toastification|izitoast)\b""",
    "library call": r"\b(Swal\.fire|toastr\.\w+|Toastify\s*\(|toast\.(success|error|info|warning|loading|promise)|enqueueSnackbar)\b",
    "own toast code": r"(function\s+(toast|showToast|notify|showMessage|showNotification|flashMessage)\b|(const|let|var)\s+(toast|showToast|notify|showMessage)\s*=)",
    "toast markup/style": r"""(class(Name)?\s*=\s*["'{][^"'}]*\b(toast|snackbar)|^\s*[.#][\w-]*(toast|snackbar)[\w-]*\s*[{,:])""",
}
REVIEW = {
    "live region / banner": r"""role=["'](alert|status)["']|aria-live=""",
    "asks the user (keep unless only informing)": r"(?<![\w.$])(confirm|prompt)\s*\(",
    "console message the user may need": r"\bconsole\.(error|warn)\s*\(",
    "text written into a status element": r"(status|message|msg|error|notice)\w*\.(textContent|innerText|innerHTML)\s*=",
}

def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    root, found = Path(sys.argv[1]), {"REPLACE": [], "REVIEW": []}
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix not in EXT or SKIP & set(f.relative_to(root).parts[:-1]) or f.name.endswith((".min.js", "lock.json")):
            continue
        for n, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
            for level, rules in (("REPLACE", REPLACE), ("REVIEW", REVIEW)):
                for label, rx in rules.items():
                    if re.search(rx, line, re.I if "toast" in label else 0):
                        found[level].append(f"{f.relative_to(root)}:{n}  [{label}]  {line.strip()[:120]}")
    for level, hits in found.items():
        print(f"\n{level}: {len(hits)}")
        print("\n".join(hits))
    sys.exit(1 if found["REPLACE"] else 0)

main()
