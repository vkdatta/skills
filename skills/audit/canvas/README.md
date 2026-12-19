# CANVAS

**Contextual Adaptive Neural Visual Architecture Schema**

A compact project architecture mindmap (`canvas_xd.md`) that agents use as their primary navigation layer for software changes. It is unrelated to the HTML canvas element.

## Use

Give your agent this skill. It activates by itself for architecture-sensitive work (bug fixes, patches, refactors, features, API, dependency, workflow, persistence, build and deployment changes), creates `canvas_xd.md` when no map exists, uses it to read the minimum relevant set of files, and updates it when the change alters the architecture.

Pure file operations (copy, zip, upload, download, move, rename, delete, list) are outside its scope unless they also change imports, exports, configuration or deployment.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | The instructions the agent follows |
| `templates/generic-template-1.md` | Empty skeleton with the stable top-level sections |
| `templates/project-delluna-template.md` | Filled example from a real project |
| `metadata.yaml` | Name, version, category, activation and scope |
