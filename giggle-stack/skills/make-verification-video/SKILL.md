---
name: make-verification-video
description: "Record a short narrated UI or CLI demo for a PR or review. For browser changes, check the finished MP4 against the expected screen states."
---

# Make a verification video

Show the user doing the changed task in 20 to 60 seconds. Use Linux with Node.js 20 or newer. Set `$SKILL` to this directory.

## Pick the recording mode

| The change shows up in | Mode | Status |
| --- | --- | --- |
| A web page | Playwright, through `scripts/make_video.sh`. This is the default. | Tested |
| A terminal | VHS (`vhs demo.tape`) or asciinema with `agg`, if one is installed. See [reference.md](reference.md#cli-changes). | Documented, not wired into `verify.py` |
| A desktop app, and a display exists | `ffmpeg -f x11grab`. See [reference.md](reference.md#desktop-changes). | Documented, not wired into `verify.py` |

If none fits, say so and send screenshots instead.

## Steps

1. Run `bash "$SKILL/setup.sh"`. If it reports `Not ready`, fix the missing tools or explain why recording is unavailable.

2. Find the user-facing change. Read the diff and pick the one path a user takes to see it. Start the app the way the repo's README or verify skill says, and point `base_url` at it. If the change is a static site, point `serve` at the build output folder instead.

3. Adapt `$SKILL/fixture/sample.json` as `scenes.json`. See [scene fields and actions](reference.md#scene-script).
	- Aim for 3 to 6 scenes. Give each a descriptive `id`, one step and a visible result.
	- In `say`, describe the action to the viewer. Aim for 20 to 45 words total. Skip code details.
	- Set up off camera with `open` and `ready`. Show each user click. Pair a real wait with `wait_for` and `wait_text`.
	- Choose distinctive, visible English text for `expect` and `absent`. OCR can confuse I with l. It can miss non-English text and symbols, making an absence check pass incorrectly.
	- Set `"synthetic": true` only for fixtures.

4. Make the video.

	```sh
	bash "$SKILL/scripts/make_video.sh" scenes.json out/change.mp4 "$(git rev-parse --short HEAD)"
	```

5. Check `out/change.verify.json`. Fix failed scenes and repeat step 4. Never weaken the checks. For a short hold, shorten `say` or split the scene.

6. Inspect `out/change.sheet.jpg` and each click in `out/change.work/timeline.json`. Extract each frame with `ffmpeg -ss <t> -i out/change.mp4 -frames:v 1 f.png`. Cut or reshoot any frame with credentials, private data, unintended errors or a half-loaded page.

7. Attach the MP4 and captions to the chat or PR Evidence. Include the commit SHA, the path you proved and any limits. Check the source path in the MP4 metadata for private details. Keep the video and work directory out of git. Delete the work directory when done.

8. Play the video with sound in the user's player or ask them to play it. When sharing, name the player you confirmed or say playback is unconfirmed and give the measured loudness from `out/change.verify.json`.
