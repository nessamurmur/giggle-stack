# Contributing

Keep changes small. Match pstack skill layout and frontmatter. Do not copy pstack playbooks or principle bodies into this repo.

## Ready to merge

CI runs these on every pull request. To run them locally, check out [cursor/plugins](https://github.com/cursor/plugins) at `.pstack`, at the pinned commit, first:

```sh
git clone https://github.com/cursor/plugins .pstack
git -C .pstack checkout "$(jq -r '.plugins[] | select(.name == "pstack") | .source.sha' .claude-plugin/marketplace.json)"
npm install --no-save --no-package-lock ajv ajv-formats
node scripts/validate-plugins.mjs
node scripts/check-docs.mjs
BASE_REF=origin/main python3 -m unittest tests/test_repo_rules.py tests/test_check_pr_body.py tests/test_doc_paths.py tests/test_public_text.py tests/test_pstack_contract.py
node --test giggle-stack/opencode/index.test.mjs
npx @anthropic-ai/claude-code plugin validate .
```

CI also runs the [eval checks](evals/README.md#run-the-checks) on Ubuntu 24.04 with Node 22 and Gleam 1.19.2. Neither command needs a model or a login.

```sh
./eval check
./eval replay allocation-2026-12
```

`validate-plugins.mjs` checks the Cursor manifests against Cursor's schemas and that every manifest names the same version. `claude plugin validate` checks the Claude marketplace. `check-docs.mjs` checks slash commands, relative links, anchors, and skill counts in the docs. `test_repo_rules.py` checks the skill frontmatter, that every skill is described everywhere it is listed, and that the plugin version changes when a skill or hook changes. `test_pstack_contract.py` checks that the checkout is the pinned commit, what giggle-stack needs from pstack, that giggle-stack ships every cursor-team-kit skill pstack names, and that giggle-mode overrides each pstack file with PR headings. `index.test.mjs` loads the OpenCode plugin with a fake OpenCode and checks its commands and hook. Name the file, not its folder. Node runs a folder's `index.js` and calls that a pass.

When `make-verification-video` changes, CI also runs `setup.sh` and its tests. Locally, run `python3 -m unittest scripts/test_fixes.py` and `node --test scripts/record.test.mjs` from its folder. The Node test needs the Playwright install from `setup.sh`.

## Bumping pstack

The pstack entry in `.claude-plugin/marketplace.json` pins the cursor/plugins commit that giggle-stack is tested on. CI checks out that commit, and Claude Code installs pstack from it. The `pstack drift` workflow fails each Monday while cursor/plugins main has a newer pstack, and prints the commit to move to.

1. Set the entry's `sha` to the new commit and its `version` to pstack's version there.
2. Open a pull request. CI runs the contract test against the new commit.
3. Rerun `evals/pstack-baseline-2026-12/harness.py` with the new commit (set `UPSTREAM_REF`). Merge only if the median is at least 15.5 of 20 and at least 95% of the probes pass.
