# Repository rules

## Sub-features

The repository rules check plugin manifests, skill metadata, documentation links, and version changes.

## How to get to it (user POV)

Run the verification command from the repository root. It runs the Ready-to-merge command from `CONTRIBUTING.md` with `BASE_REF=origin/main`.

## Driving it with Python unittest

The verifier runs `python3 -m unittest tests/test_repo_rules.py tests/test_check_pr_body.py` with `BASE_REF=origin/main`.

## Gotchas

The version check needs the base ref. A skill change without a plugin version bump fails when `origin/main` is available.
