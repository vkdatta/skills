# Status Notch

A floating notch for websites: one place for messages, running jobs and a debug log. Ported from the Delluna portals.

## Use
Give your agent this skill and say: "Add the status notch to my site."

By hand: `python3 scripts/install.py path/to/static`, add the printed tags, edit `status-notch/theme.css`.
To try it, open `templates/demo.html`.

## Contents
    scripts/     install.py (copy into a site), audit.py (find old toasts and alerts)
    templates/   notch.js, notch.css, theme.css, demo.html
    SKILL.md     instructions for agents
    metadata.yaml

## Features
Rest circle, pill and card states; pulse loader and progress; Activity and Debug views with a stepper and swipe;
5,000-entry logs kept across reloads; copy and JSON download; hold-to-drag with snapping; avoids covering controls;
stays above dialogs and fullscreen.

## Differences from Delluna
- Starts top middle (Delluna: bottom right).
- A job that throws is logged as failed (Delluna logs it as success).
- Built-in SVG icons instead of `delluna-icon`; colors moved into `theme.css`.
- Wrapped so it doesn't clash with your globals, and shielded from common page button styles.

## Needs
A modern browser. No packages. The popover API keeps it above dialogs; older browsers fall back to `z-index`.
