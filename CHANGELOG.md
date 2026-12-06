# Changelog

Notable changes to giggle-stack, starting at 0.3.7.

## 0.3.8

- Verification videos convert full-range recordings to limited range, so the MP4 is `yuv420p` and passes `verify.py` on the Playwright Chromium that a fresh `setup.sh` installs. CI found this.
- CI runs on every pull request: manifest schemas, docs links and slash commands, the repo tests, a contract test against pstack, and the video tests when that skill changes.

## 0.3.7

- Verification videos shift click marks from a blue and magenta frame recorded on a blank page before the app loads. If that frame is missing from the file, the recorder tries again, up to 3 times, before it opens the app.
- The sample build test fails when the video toolchain is missing.
