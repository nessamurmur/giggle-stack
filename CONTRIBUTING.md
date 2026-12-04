# Contributing

Keep changes small. Match pstack skill layout and frontmatter. Do not copy pstack playbooks or principle bodies into this repo.

## Ready to merge

- JSON valid. `.cursor-plugin/marketplace.json` and `giggle-stack/.cursor-plugin/plugin.json` parse as JSON and match the Cursor schemas in [cursor/plugins](https://github.com/cursor/plugins) (`schemas/marketplace.schema.json`, `schemas/plugin.schema.json`). `name` is kebab-case. `source` is `giggle-stack`. Paths are relative.
- Skills follow pstack conventions. Each skill is `giggle-stack/skills/<name>/SKILL.md` with `name` and `description` frontmatter. Principle skills set `disable-model-invocation: true`. `go-deep`, `pr-description`, and `property-based-testing` are not principles, so they do not set `disable-model-invocation`. `giggle-mode` only routes to `poteto-mode`. It adds Usefulness under Core after Experience First, and Properties at the Boundary under Verification.
- README accurate. It says this requires pstack, how to import and install the team marketplace, how to run `/giggle-mode`, and the Usefulness and Properties at the Boundary principles.
- Hooks work in every tool.
  - `giggle-stack/hooks/hooks.json` (Claude Code and Codex) parses as JSON.
  - `giggle-stack/hooks/cursor.json` (Cursor) parses as JSON.
  - `.claude-plugin/marketplace.json` parses as JSON.
  - `giggle-stack/.codex-plugin/plugin.json` parses as JSON.
  - `python3 -m unittest tests/test_check_pr_body.py` passes.
  - The `version` in `.cursor-plugin/plugin.json` and `.codex-plugin/plugin.json` is the same, and it changes when a skill or hook changes, because Codex stores an installed plugin under its version.
