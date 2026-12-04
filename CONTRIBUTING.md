# Contributing

Keep changes small. Each skill is `giggle-stack/skills/<name>/SKILL.md`. Add agent text only when a check cannot enforce the rule.

## Ready to merge

```sh
BASE_REF=origin/main python3 -m unittest tests/test_repo_rules.py tests/test_check_pr_body.py
```

`test_repo_rules.py` checks the manifests, the skill frontmatter, that every skill is described everywhere it is listed, and that the plugin version changes when a skill or hook changes.

When `make-verification-video` scripts change, also run `python3 -m unittest scripts/test_fixes.py` and `node --test scripts/record.test.mjs` from its folder. The Node test needs the Playwright install from `setup.sh`.
