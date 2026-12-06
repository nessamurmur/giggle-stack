# Contributing

Keep changes small. Match pstack skill layout and frontmatter. Do not copy pstack playbooks or principle bodies into this repo.

## Ready to merge

```sh
BASE_REF=origin/main python3 -m unittest tests/test_repo_rules.py tests/test_check_pr_body.py
```

`test_repo_rules.py` checks the manifests, the skill frontmatter, that every skill is described everywhere it is listed, and that the plugin version changes when a skill or hook changes.

When `make-verification-video` scripts change, also run `python3 -m unittest scripts/test_fixes.py` and `node --test scripts/record.test.mjs` from its folder. The Node test needs the Playwright install from `setup.sh`.

## Pull request check

The `pr-lint` workflow runs on every pull request. The script and its settings are in `.github/pr-lint/`. It fails when the description has no `Public-safety scan:` and `Blockers left:` lines, when the branch is not `nes-<N>-<slug>`, `docs/<slug>` or `garden/<slug>`, when the title, description or a commit message contains a ticket id, a decision id, a session or chat link, a machine path or a name on the deny list in `config.json`, or when the branch is behind `main`. The branch name may carry the ticket key. It warns above about 400 changed lines outside test paths.

The `doc-shas` job fails when a `*.md` file quotes a commit id that is not on `main`. The unit tests:

```sh
python3 -m unittest discover -s .github/pr-lint -p 'test_*.py'
```
