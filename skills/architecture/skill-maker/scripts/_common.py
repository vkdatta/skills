"""Shared helpers for skill-maker scripts: root discovery, frontmatter, metadata, style lint. Stdlib only."""
import os, re

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
BUNDLED_DIRS = ("templates", "scripts", "references", "library", "examples", "tests")
WRONG_DIRS = {"template": "templates", "script": "scripts", "reference": "references", "refs": "references"}
REQUIRED_META = ("name", "display_name", "version", "category", "summary", "description", "entrypoint")
MAX_DESC, MAX_SUMMARY, MAX_NAME, MAX_LINES = 1024, 140, 64, 500

UK_US = {
    "centreline": "centerline", "centrelines": "centerlines", "centred": "centered", "centres": "centers",
    "centre": "center", "licences": "licenses", "licence": "license", "colours": "colors", "colour": "color",
    "coloured": "colored", "behaviours": "behaviors", "behaviour": "behavior", "recognisable": "recognizable",
    "recognise": "recognize", "authorised": "authorized", "rasterisers": "rasterizers", "organisations": "organizations",
    "organisation": "organization", "organise": "organize", "summarised": "summarized", "summarise": "summarize",
    "neighbourhood": "neighborhood", "neighbours": "neighbors", "neighbour": "neighbor", "initialisation": "initialization",
    "initialise": "initialize", "deserialisation": "deserialization", "serialisation": "serialization",
    "normalise": "normalize", "normalised": "normalized", "localisation": "localization", "optimise": "optimize",
    "optimised": "optimized", "capitalisation": "capitalization", "analyse": "analyze", "analysed": "analyzed",
    "artefact": "artifact", "artefacts": "artifacts", "grey": "gray", "favour": "favor", "honour": "honor",
    "whilst": "while", "amongst": "among", "programme": "program", "judgement": "judgment", "minimise": "minimize",
    "maximise": "maximize", "customise": "customize", "synchronise": "synchronize", "visualise": "visualize",
}
VENDORS = re.compile(r"\b(ChatGPT|Gemini|Kimi|Grok|DeepSeek|Copilot)\b")


def find_root(start=None):
    """Nearest ancestor directory named 'skills' (the skills root), or None."""
    d = os.path.abspath(start or os.path.dirname(os.path.abspath(__file__)))
    while True:
        if os.path.basename(d) == "skills":
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def discover(root):
    """Skill directories under root (any depth). A directory holding SKILL.md is a skill; do not descend into it."""
    found = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if not d.startswith(".") and d != "node_modules")
        if "SKILL.md" in fns:
            found.append(dp)
            dns[:] = []
    return sorted(found)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse_frontmatter(text):
    """Return (dict, error, body_start_line). Only top-level 'key: value' lines; indented lines are continuations."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, "no frontmatter (file must start with ---)", 0
    data, last, cont = {}, None, set()
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return (data, cont), None, i + 1
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            last = m.group(1); data[last] = m.group(2).strip()
        elif line.strip() and last:
            cont.add(last)
    return None, "frontmatter is not closed with ---", 0


def parse_top_level(text):
    out = {}
    for line in text.split("\n"):
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def unquote(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def check_scalar(value, label, limit):
    """Single-line YAML-safe scalar. Returns a list of problems."""
    probs = []
    if not value:
        return [f"{label} is empty"]
    if value[0] in ">|":
        return [f"{label} must be one line (no > or | block scalars)"]
    quoted = value[0] in "\"'"
    if quoted:
        if len(value) < 2 or value[-1] != value[0]:
            probs.append(f"{label} has an unclosed quote")
    else:
        if value[0] in "[]{}&*!%@`#,":
            probs.append(f"{label} must not start with {value[0]!r}")
        if ": " in value:
            probs.append(f"{label} contains ': ' (invalid YAML unquoted); rephrase with a comma, dash or parentheses")
        if " #" in value:
            probs.append(f"{label} contains ' #' (starts a YAML comment)")
    if len(unquote(value)) > limit:
        probs.append(f"{label} is {len(unquote(value))} chars (limit {limit})")
    return probs


def prose_lines(text):
    """Yield (lineno, line, raw) outside fenced code; line has inline code spans blanked out."""
    code = False
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            code = not code
            continue
        if code:
            continue
        yield n, re.sub(r"`[^`]*`", "``", line), line


def headings(text):
    code, out = False, []
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            code = not code
            continue
        m = None if code else re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if m:
            out.append((n, len(m.group(1)), m.group(2)))
    return out


def style_issues(text, frontmatter_lines=0):
    """House-style lint for prose. Returns [(lineno, message)]."""
    issues = []
    uk = re.compile(r"\b(" + "|".join(sorted(UK_US, key=len, reverse=True)) + r")\b", re.I)
    for n, line, raw in prose_lines(text):
        if n <= frontmatter_lines:
            continue
        for m in uk.finditer(line):
            issues.append((n, f"British spelling '{m.group(0)}' (use '{UK_US[m.group(0).lower()]}')"))
        for ch, what in (("\u2014", "em dash"), ("\u2013", "en dash"), ("\u2192", "arrow"),
                         ("\u201c", "curly quote"), ("\u201d", "curly quote"), ("\u2019", "curly apostrophe")):
            if ch in line:
                issues.append((n, f"{what} (use ASCII: ':' or ',' for dashes, '-' in ranges, '->' for arrows, straight quotes)"))
        if re.match(r"^\s*You are\b", line):
            issues.append((n, "role-play opener 'You are ...' (give instructions, not a persona)"))
        if re.search(r"\b(the|an|another|a future) AI\b", line):
            issues.append((n, "say 'the agent', not 'the AI'"))
        if VENDORS.search(line):
            issues.append((n, "vendor name (skills are host-neutral; describe the capability instead)"))
        if line.strip() == "---":
            issues.append((n, "horizontal rule in body (use headings)"))
        if re.search(r"\bTODO\b", raw):
            issues.append((n, "unfinished TODO marker"))
    return issues
