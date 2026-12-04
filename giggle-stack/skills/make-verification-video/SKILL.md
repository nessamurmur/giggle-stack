---
name: make-verification-video
description: "Use when you need a short narrated video that proves a UI or CLI change works from a user's point of view, for a pull request, a review, or a demo. Records the change with a visible cursor and click ripples, adds a free local voice-over and captions, paces each scene so a viewer can follow it, and checks the finished MP4 for sound, pacing, and on-screen state."
---

# Make a verification video

Make a 20 to 60 second MP4 that shows a user doing the changed thing and seeing it work. A narrator says what happens. The video passes `verify.py` before anyone sees it.

This skill runs on Linux (Debian or Ubuntu) only. `setup.sh` exits on any other system. It needs Node.js 20 or newer. Playwright 1.65.2 does not start on Node 18.

All paths below are relative to the directory that holds this `SKILL.md`. Call it `$SKILL`.

## Pick the recording mode

| The change shows up in | Mode | Status |
| --- | --- | --- |
| A web page | Playwright, through `scripts/make_video.sh`. This is the default. | Tested |
| A terminal | VHS (`vhs demo.tape`) or asciinema with `agg`, if one is installed. See [reference.md](reference.md#cli-changes). | Documented, not wired into `verify.py` |
| A desktop app, and a display exists | `ffmpeg -f x11grab`. See [reference.md](reference.md#desktop-changes). | Documented, not wired into `verify.py` |

If none fits, say so and send screenshots instead.

## Steps

1. Run the one-time setup. It is safe to run again.

	```sh
	bash "$SKILL/setup.sh"
	```

	It installs Playwright with Chromium, the Kokoro voice, and the model files into `~/.cache/make-verification-video`. It installs `ffmpeg` and `tesseract` with apt when it can. It needs Node.js 20 or newer. If it prints `Not ready`, fix what it names, or report that the video cannot be made here.

2. Find the user-facing change. Read the diff and pick the one path a user takes to see it. Start the app the way the repo's README or verify skill says, and point `base_url` at it. If the change is a static site, point `serve` at the build output folder instead.

3. Write a scene script, `scenes.json`. Copy `$SKILL/fixture/sample.json` and edit it. Follow these rules:
	- Use 3 to 6 scenes. Each scene shows one step and ends on the result of that step.
	- Give each scene an `id` that names the step, like `generate` or `search`. Do not use letters like `A` and `B`.
	- Write `say` as plain words to the viewer, from the user's side: "Press Generate report." Do not narrate code. Keep the narration to 20 to 45 words for a video under a minute.
	- Put the navigation that sets up a scene in `open` and `ready`, so it happens off camera.
	- Use a `click` for each step the user takes. Each click gets a ripple.
	- Add a `wait_for` with a `wait_text` for any real wait, such as a spinner. The video speeds up a wait only when it lasts more than 2 seconds.
	- List the text that proves the step worked in `expect`, and the text that must be gone in `absent`. An empty `expect` is an error. The OCR check verifies English text only. It cannot read non-English text, or text that is only a symbol such as `✓`, so an `absent` check on that text passes even when the text is on screen. OCR can read a capital I as a lower-case l, so pick text that does not depend on that letter.
	- Mark the script `"synthetic": true` only when it records a fixture, never for a real site.

	[reference.md](reference.md#scene-script) lists every field and action.

4. Make the video.

	```sh
	bash "$SKILL/scripts/make_video.sh" scenes.json out/change.mp4 "$(git rev-parse --short HEAD)"
	```

	It writes `change.mp4`, captions in `change.srt`, a poster in `change.jpg`, six frames in `change.sheet.jpg`, and the check results in `change.verify.json`. The script exits with 1 when a check fails.

5. Fix every failed check, then run step 4 again. A failure names the scene and the second. Change the scene script, not the checks. For example, if a hold is too short, shorten `say` or split the scene.

6. Look at the frames before you share the video. Open `change.sheet.jpg`. Pull a frame at each click time from `change.work/timeline.json` with `ffmpeg -ss <t> -i change.mp4 -frames:v 1 f.png`, and look at it. Cut or reshoot anything that shows a password, an email address, private data, an error you did not mean to show, or a half-loaded page.

7. Share the video. Attach `change.mp4` and `change.srt` to the pull request or the chat. In a pull request, put the video in the Evidence section that the `pr-description` skill sets up. Say what the video proves and what it does not prove. A smooth run proves only the path it shows. The recording keeps the page's Content-Security-Policy, so a control that the page's own policy blocks stays blocked in the video. Put the commit SHA in your message. The video has the SHA in its metadata, not on screen. The comment tag stores `source=` plus only the scheme, host, and path of `base_url`. Userinfo, query, and fragment are left out, so a token in the URL is not written into the file. Do not commit the video or the `change.work/` folder. Delete the folder when you are done.

8. Confirm that it plays with sound. Play it in the user's player, or ask the user to play it. Your message that shares the video must say one of two things: that you played it with sound, and in which player, or that you could not confirm playback. In the second case, give the measured loudness from `verify.json`.

## What the checks hold you to

`scripts/verify.py` measures the finished MP4 itself, not the numbers the build wrote. It fails the video when any of these is false:

- The file is H.264 at the script's viewport, 1280x720 by default, with an AAC 48 kHz stereo track and fast start.
- Integrated loudness is -16 LUFS, plus or minus 1. True peak is at or below -1.0 dBTP.
- Speech sits under every caption and nowhere else. Each caption starts within 0.25 seconds of its speech.
- Each scene lasts at least 4 seconds. The narration for a scene ends before its cut. The final state stays on screen for at least 2 seconds after the action and the narration end.
- Each transition is a 0.7 second dip through a plain frame, never a double image of two pages.
- The video ends on a held final state, 2.0 to 3.6 seconds after the last action or word. No silence lasts more than 5 seconds.
- Each English `expect` text is on screen during its scene's hold, and each English `absent` text is not. An `absent` check on non-English text, or on text that is only a symbol, passes even when that text is on screen, because the OCR cannot read it. Each burned-in caption reads back by OCR.
- A click ripple shows at every click.
- A sped-up wait was longer than 2 seconds, carries a speed badge, and shows its `wait_text`.
- Chapters are embedded only when the video is longer than 60 seconds.
- No black frames. No still picture longer than 1 second outside narration, a planned hold, or the cursor moving to a click.

## Voices

The default voice is Kokoro `af_heart`. It runs on the CPU, needs no key, and has Apache-2.0 weights. To use another Kokoro voice, set `voice` in the scene script. Paid voices, such as OpenAI or ElevenLabs, need their own API key and a change to `scripts/tts.py`. This skill ships no code for them.
