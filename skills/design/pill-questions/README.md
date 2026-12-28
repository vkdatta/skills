# Pill Questions

A connected pill of questions for websites and web apps. Each segment is one question: it opens a stacked menu with a typed answer that is checked as you type, options shown as radio, checkboxes or plain rows, a date picker, and follow-up questions that open deeper menus. Ships with light and dark themes.

## Use

Give your agent this skill and say: "Add a pill of questions for year, priority, owner and due date to my project page, themed to the site."

By hand: `python3 scripts/install.py path/to/static`, add the printed tags, edit `pill-questions/theme.css`, then call `PillQuestions.mount(el, { questions })`.
To try it, open `templates/demo.html`: it is a single self-contained file, so it works from a file picker or a phone. Rebuild it with `python3 scripts/build_demo.py` after editing a template.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | The instructions the agent follows |
| `metadata.yaml` | Name, version, category, description |
| `scripts/install.py` | Copies the component into a site and prints the tags |
| `scripts/build_demo.py` | Rebuilds the single-file demo from the sources |
| `templates/pill-questions.js` | The component and its small API |
| `templates/pill-questions.css` | Structure, shape and motion |
| `templates/theme.css` | Fonts and colors, light and dark; the only file to edit |
| `templates/fonts.css` | Optional fonts for the original look |
| `templates/demo.src.html` | Demo source, with linked files |
| `templates/demo.html` | Working example, one self-contained file (generated) |

## Features

Connected segments with big outer and small inner corners; a segment keeps its width in every state; live validation with empty, open, answered and invalid states; stacked menus with measured motion; tap the top row or the card behind to go back; tap the question to expand; radio, checkbox or plain rows; a six-week date picker; follow-up questions per option; full keyboard support; `onChange` and `answers()` for the host app.

## Needs

A modern browser (CSS `:has()`, Web Animations). No packages. Mount from client code only.
