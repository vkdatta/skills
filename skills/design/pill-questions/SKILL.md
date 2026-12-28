---
name: pill-questions
description: Add a connected pill of questions (year, priority, owner, due) whose segments open stacked menus with a validated typed answer, radio, checkbox or plain options, a date picker and follow-up questions, in light and dark themes, to any website or web app. Use whenever someone asks for pill questions, a decision pill, a segmented question bar, answer pills with validation, a pill that opens stacked menus, or to port this pill component into another project, even if they never say this skill's name. Not for plain select boxes or full multi-field forms.
---

# Pill Questions

A connected pill where each segment is one question. Tapping a segment opens a menu with a typed answer, options (radio, checkbox or plain rows), an optional date picker and follow-up questions that open deeper menus as a stack. Every answer is checked as it is typed, and each segment shows its state: empty, open, answered or invalid.
**Install the bundled component as it is and theme it: the shape, the stack and the motion are the product.** Only `theme.css` changes per site. It does not cover plain select boxes or forms with many free fields.

## Fast path

| The request is... | Do this |
|---|---|
| a pill of questions or answers on a page | steps 1 to 5 |
| match the site's look, or light and dark | step 3 only |
| other questions, options, texts or languages | step 2, configuration only |
| one dropdown, or a form with many fields | do not use this skill; say why |

Budget: one install, one theme pass, one browser check at phone and desktop widths. Stop when step 5 passes.

## 1. Look at the project first
Find the static or public folder, the page or component that should hold the pill, the site's color tokens and fonts, its light and dark switch, and where the answers must go (state, form, request). Pick the questions from the user's request; if none are given, use the ones in `templates/demo.html` and say so.

## 2. Install and mount

    python3 scripts/install.py <static-dir>            add --fonts for the original look (classy and Source Code Pro)

Add the printed tags (`theme.css` and `pill-questions.css` in the head, `pill-questions.js` at the end of the body). Then mount from client code only, because the script reads `document`:

    const pq = PillQuestions.mount(el, { questions, onChange: (answers, changed) => save(answers) });

In React, Vue or Svelte, mount in an effect or mounted hook on a ref and call `pq.destroy()` in the unmount hook. In server-rendered pages, mount after load.

A question is `{ label, question, rule, ok, options }` plus `type: "date"` for a date question.

| Part | Meaning |
|---|---|
| `ok(text)` | returns true or false; use `PillQuestions.rules.any`, `.words`, `.year`, `.date(extraWords)` or your own |
| `rule` | the hint under the question, shown red while the answer is invalid |
| `options` | a string is a row to pick; `[name, children, followUp]` opens a deeper menu |
| `followUp` | a string (answered in words) or `{ ask, rule, ok }` for its own check |

Read answers with `pq.answers()`: each question gives `state` (`empty`, `answered`, `invalid`), `picks` (paths such as `Older/2024`), `typed` and `follow`. Other methods: `pq.reset()`, `pq.open(label)`.
Option rows: call `PillQuestions.setOptionStyle("radio" | "checkbox" | "none")`. Checkbox mode allows several picks and keeps the menu open; the other two close it. Texts live in `PillQuestions.strings`: change them before `mount()` to translate.

## 3. Theme
Edit `theme.css` only: the two font stacks and the `--pq-*` colors, for light and dark, using the site's own tokens and its own dark selector. Replace the placeholder `<html data-theme>` hooks with the site's switch.
Check answered (green), invalid (red) and open (blue) in each mode, and the dimmed cards behind the front menu. **Do not change sizes, radii or motion**, because they were measured from the reference and tuned together.
`classy` loads from a remote address in `fonts.css`; if it is blocked the text falls back to the system font. Say so when you use `--fonts`.

## 4. Behavior to keep
- A segment reserves the width of its longest text (label, "Answered", "! Invalid"), so it never changes size when its state changes.
- All pill text is lower case. This is a rule in `pill-questions.css`; keep it unless the user asks otherwise.
- The menu opens below the pill, or above when there is no room. Each deeper menu grows out of the one before it while the earlier cards sit behind it, 10px higher and 5% smaller, two levels visible.
- Tapping the top row of a deeper menu, or the card behind it, goes back one level. Tapping the question or its hint expands or shrinks the menu. Enter in an answer box closes it.
- Motion: a card changes height in 360ms on `cubic-bezier(.4,0,.2,1)`; old content fades out (30ms delay, 110ms), then new content fades in (120ms delay, 200ms). Reduced motion turns it off.
- Keyboard: ArrowDown opens a segment, arrows move through rows, ArrowRight opens a deeper menu, ArrowLeft goes back, Escape closes one level, Tab closes all.
- The date picker always shows six weeks so the menu keeps its height. A picked day is the same as a typed date.

Do not edit `pill-questions.js` to add features per site; extend through `questions`, `onChange` and `strings`. If the behavior itself must change, tell the user and stop.

## 5. Verify, then report
- Open `templates/demo.html` (or the installed page) in a browser. The demo is one self-contained file, so it also opens from a file picker or a phone; after editing any template run `python3 scripts/build_demo.py` to rebuild it. Check: open a segment, pick an option, open a deeper menu and go back, type an invalid then a valid answer, pick a date, switch option style, switch light and dark, resize to phone width.
- Check that `onChange` receives the answers and that nothing else on the page draws over the menus.
- If no browser is available, say so and report only what you read in the files. Never describe visuals you did not see.
- Report in a few lines: what was installed and where, the questions used, how answers are stored, the theme tokens mapped, and anything not tested.

Done means: the pill mounts without console errors, both themes read well, answers reach the project, and no copy of the old question UI is left behind.

## Files

- `scripts/install.py`: copies the component into a site, keeps an existing `theme.css`, prints the tags to add
- `scripts/build_demo.py`: rebuilds `templates/demo.html` as one self-contained file from `demo.src.html` and the other templates
- `templates/pill-questions.js`: `PillQuestions.mount`, rules, strings and option styles; do not edit per site
- `templates/pill-questions.css`: structure, shape and motion; no colors; do not edit per site
- `templates/theme.css`: fonts and `--pq-*` colors for light and dark; the only file to edit
- `templates/fonts.css`: optional `classy` and embedded Source Code Pro for the original look
- `templates/demo.html`: the working example as one self-contained file (generated; do not edit)
- `templates/demo.src.html`: its source, with four questions, both pills, and option style and theme controls
- `README.md`: human-facing overview
- `metadata.yaml`: name, version, category, description
