# Contributing

Keep changes small. Match pstack skill layout and frontmatter. Do not copy pstack playbooks or principle bodies into this repo.

## Ready to merge

CI runs these on every pull request. To run them locally, check out [cursor/plugins](https://github.com/cursor/plugins) at `.pstack` first:

```sh
git clone --depth 1 https://github.com/cursor/plugins .pstack
npm install --no-save --no-package-lock ajv ajv-formats
node scripts/validate-plugins.mjs
node scripts/check-docs.mjs
BASE_REF=origin/main python3 -m unittest tests/test_repo_rules.py tests/test_check_pr_body.py tests/test_pstack_contract.py
```

`validate-plugins.mjs` checks the manifests against Cursor's schemas and that every manifest names the same version. `check-docs.mjs` checks slash commands, relative links, anchors, and skill counts in the docs. `test_repo_rules.py` checks the skill frontmatter, that every skill is described everywhere it is listed, and that the plugin version changes when a skill or hook changes. `test_pstack_contract.py` checks what giggle-stack needs from pstack and cursor-team-kit, and pins their known conflict over PR headings.

When `make-verification-video` changes, CI also runs `setup.sh` and its tests. Locally, run `python3 -m unittest scripts/test_fixes.py` and `node --test scripts/record.test.mjs` from its folder. The Node test needs the Playwright install from `setup.sh`.
