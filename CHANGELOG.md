# Changelog

Notable changes to giggle-stack, starting at 0.3.7.

## 0.3.8

- `/giggle-mode` no longer stops when `cursor-team-kit` is missing. It runs pstack's `unslop` on the diff wherever poteto-mode calls for `/deslop`, so it works in Claude Code, which has no cursor-team-kit build.

## 0.3.7

- Verification videos shift click marks from a blue and magenta frame recorded on a blank page before the app loads. If that frame is missing from the file, the recorder tries again, up to 3 times, before it opens the app.
- The sample build test fails when the video toolchain is missing.
