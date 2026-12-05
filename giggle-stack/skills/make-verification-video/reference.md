# make-verification-video reference

## Scene script

A scene script is one JSON file. `fixture/sample.json` is a short example, and `fixture/long.json` is a 9-scene example that runs past 60 seconds.

Top-level fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `title` | yes | Written to the MP4 `title` tag. |
| `serve` | one of `serve` or `base_url` | A folder, relative to the script, that the recorder serves on `127.0.0.1`. Folders serve their `index.html`, files get their real content type, and a missing path gets `404.html` with status 404. |
| `base_url` | one of `serve` or `base_url` | A running app or a public site, such as `http://localhost:3000`. |
| `synthetic` | no | Set to `true` only for fixture data. The metadata then says `source=synthetic fixture`. Otherwise it names the scheme, host, and path of `base_url`. Userinfo, query, and fragment are left out. |
| `voice` | no | A Kokoro voice. The default is `af_heart`. |
| `speed` | no | Speech rate. The default is `1.0`. |
| `speedup` | no | Speed factor for long waits. The default is 5. |
| `viewport` | no | `[width, height]`. The default is `[1280, 720]`. `verify.py` checks the video against the viewport in the script. |
| `block` | no | Host names to block while recording. The default blocks common analytics hosts, so a recording does not count as a visit. |
| `scenes` | yes | The list of scenes, in order. |

Scene fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | A short name for the step, such as `search`. It names the narration files and the checks. |
| `chapter` | no | The chapter title. The default is the `id`. Chapters are embedded only when the video runs past 60 seconds. |
| `open` | no | A path to load off camera before the scene starts. |
| `ready` | no | A target to wait for off camera before the scene starts. |
| `say` | yes | The narration. Each sentence becomes one caption. |
| `actions` | no | Steps in order. See the next table. |
| `expect` | no | Text that must be on screen while the scene holds its final state. OCR reads only the recorded viewport, so anything below the fold fails. |
| `absent` | no | English text that must not be on screen then. OCR reads only the recorded viewport, the same as `expect`, so text below the fold passes. Non-English or symbol-only text passes even when it is on screen. |

A target is one of `{"role": "button", "name": "Save"}`, `{"text": "Save"}`, `{"label": "Email"}`, `{"placeholder": "Search"}`, `{"testid": "done"}`, or `{"css": "header a[href='/search/']"}`. Add `"nth": 1` to pick a later match. A plain string is a text target.

Actions:

| Action | Example | What it does |
| --- | --- | --- |
| `click` | `{"click": {"role": "link", "name": "Settings"}, "url": "/settings/"}` | Scrolls the target into view if needed, eases the cursor to it, pauses 0.4 seconds, and clicks with a ripple. Give `url` when the click opens a page, so the recorder waits for that page. |
| `hover` | `{"hover": {"text": "Gizmos"}}` | Eases the cursor to the target. |
| `type` | `{"type": "giz", "into": {"role": "searchbox"}}` | Types one key at a time, 90 ms apart. Change it with `delay`. |
| `press` | `{"press": "Enter"}` | Presses one key or chord. |
| `scroll` | `{"scroll": {"css": "h2"}, "at": 0.3}` or `{"scroll": 400}` | Scrolls smoothly to a target, placing it at `at` of the viewport height, or by a number of pixels. |
| `wait_for` | `{"wait_for": {"testid": "done"}, "wait_text": "Building report"}` | Waits until the target is visible. A wait longer than 2 seconds plays at `speedup` with a badge. `wait_text` is the text `verify.py` expects during the wait. |
| `pause` | `{"pause": 1.0}` | Holds for a number of seconds. Use it rarely. The scene already holds after its last action. |

`scripts/timing.json` holds the pacing numbers: the 2.2 second hold, the 0.35 second fade on each side of a cut, the cursor speed, and the 60 second chapter threshold. Change pacing there, not in the scripts.

## Files

| File | Role |
| --- | --- |
| `setup.sh` | Installs everything into `~/.cache/make-verification-video` on Linux (Debian or Ubuntu). It needs Node.js 20 or newer and exits on any other system. Set `MVV_HOME` to use another folder. |
| `scripts/make_video.sh` | Runs narration, recording, the build, and the checks, and makes the contact sheet. |
| `scripts/tts.py` | Narrates each sentence with Kokoro and measures its length. |
| `scripts/record.mjs` | Records the scenes with Playwright. Each scene holds until its narration is done. |
| `scripts/build.py` | Cuts the scenes, speeds up long waits, adds the dips, captions, loudness-normalised voice, and chapters. |
| `scripts/verify.py` | Measures the finished MP4 and fails it when a rule is broken. |
| `fixture/app/` | A three-page synthetic app: Reports, Settings, and Search. `csp.html` is served with `style-src 'self'`. `handler.html` is served with `script-src 'self'`. |
| `scripts/record.test.mjs` | `node --test scripts/record.test.mjs` from this skill directory. It uses the Playwright install from `setup.sh`. |
| `scripts/test_fixes.py` | From this skill directory, `python3 -m unittest scripts/test_fixes.py`. From the `scripts` directory, `python3 -m unittest test_fixes.py`. After `setup.sh`, that run builds `fixture/sample.json` and requires every check to pass. Without the toolchain that build fails and names what is missing. |

## Why it works this way

**Narration first, then recording.** `tts.py` runs before `record.mjs`. The recorder knows how long each scene's narration lasts, so it keeps filming the real page until the narration and a 2.2 second hold are done. Nothing is frozen in the edit to cover a gap, and the narration never runs into the next scene.

**Scenes, not one take cut by fixed marks.** One take cut at three fixed anchors cannot name a check when a page needs more steps. Each scene has its own name, its off-camera setup, and its own checks. A check can never point at an anchor that does not exist.

**A dip, not a dissolve.** Each cut fades out to a plain colour for 0.35 seconds and fades in for 0.35 seconds. The colour is the average of the frames on both sides, so a light page dips to a light tint, not to black. A dissolve between two text pages shows both pages at once, and that is hard to read.

**Click marks follow a blue and magenta frame.** The click clock starts before Playwright writes its first frame, and that frame's timestamp is 0. Before the app loads, the recorder opens a blank page it answers itself, on the app's origin, and covers that page with blue on the left and magenta on the right. The cover changes on every animation frame until a decoded frame of the recording shows that pattern. The wait stops at 8 seconds. If no saved frame shows it, the recorder tries again, up to 3 times, before it opens the app. It removes the cover only after a saved frame shows it, leaves the blank page showing, then loads the app and runs it once. It finds the end of that pattern at the start of the finished file and moves every mark by the difference between that end and the clock. A plain blue splash is not that pattern. A dialog on the app cannot cover the marker, because the marker is painted before the app loads. The marker is gone before the first scene, so the finished video does not show it. When the finished file has no matching frame, recording stops and the app is not opened again. No video is built from unshifted marks.

**A cursor and a ripple drawn in the page.** Playwright video draws no mouse. The recorder injects an arrow with its hotspot at the tip, moves it on animation frames with ease-in-out, pauses before each click, and draws a ripple on mouse down. The cursor is an SVG element and its style is an adopted stylesheet, so it shows on a page that blocks inline styles. The ripple is a circle painted on a canvas for 0.8 seconds. Each animation frame redraws it, so the recording gets a new frame while it is visible. The page's Content-Security-Policy stays in force, so an inline script that policy blocks does not run. The position and a recent click are kept in `sessionStorage`, so the cursor and the ripple carry over when a click opens a new page. After the last click in a scene, the cursor moves off the label it clicked.

**Holds paced on animation frames.** The recorder never calls `waitForTimeout` and never waits for `networkidle`. It waits for a target to be visible, and it holds by counting animation frames in the page.

**Record at the viewport size.** Playwright scales a recording down but never up, so the video matches the script's viewport. The default is 1280x720. `verify.py` checks the picture against that viewport.

**Speed up only real waits.** A wait plays fast only when it lasted more than 2 seconds. `verify.py` then checks that the badge is on screen and that the page shows the `wait_text`. The speed badge is expected in the top-right corner. A short wait plays at normal speed, because a speed-up there reads as a jump.

**Loudness.** The voice track is normalised in two passes to -16 LUFS integrated with a -1.5 dBTP ceiling. That level is the common target for web and podcast audio, so the voice sounds about as loud as other videos in the same player.

**Captions.** Captions are burned in at 26 pixels on a dark box, one sentence per cue, and timed from the measured audio. An `.srt` sidecar goes with each video for players that show their own captions.

**Chapters only on long videos.** Chapters help a viewer jump around a long video. In a 25 second video they add clutter, so they are embedded only past 60 seconds. `fixture/long.json` tests that path.

**The SHA in metadata, not on screen.** The commit SHA goes in the MP4 `comment` tag and in the message that shares the video. An on-screen stamp distracts the viewer.

**Checks on the real file.** `verify.py` reads the MP4, not the build's own numbers, for loudness, speech, captions, ripples, and screen text. The build's timeline says where to look. OCR text and caption text are compared after normalising. `expect` and `absent` verify English text only. An empty `expect` is an error. The OCR cannot read non-English text, or text that is only a symbol, so an `absent` check on that text passes even when the text is on screen. Tesseract reads a capital I as a lower-case l at small sizes, so pick `expect` text that does not hinge on those letters.

## CLI changes

If the change shows up in a terminal, record it with VHS or asciinema.

- VHS (MIT) renders a `.tape` script to MP4 and needs `ttyd` and `ffmpeg`. Write `Output demo.mp4`, `Set Width 1280`, `Set Height 720`, `Set FontSize 22`, the commands, and a `Sleep 2s` after each result so the result holds.
- asciinema (GPL-3.0) records a `.cast` file. Convert it with `agg` (Apache-2.0) to a GIF, then to MP4 with `ffmpeg`.

`verify.py` is built for browser scene scripts and does not check terminal videos. Check loudness and holds by hand with the `ffmpeg` commands it uses, or send the terminal video without narration.

## Desktop changes

If the change is in a desktop app and a display exists, record the display with `ffmpeg -f x11grab -video_size 1280x720 -i :0.0`. Under `xvfb-run`, start the app inside the virtual display first. `verify.py` does not check these videos either.

## Rejected options

| Option | Licence or cost | Why not |
| --- | --- | --- |
| Piper TTS | GPL-3.0 code, voice licences vary by voice | Kokoro sounds more natural at the same CPU cost, and its weights have one clear licence. |
| edge-tts | Unofficial use of a Microsoft endpoint | The endpoint can change or block use at any time. |
| OpenAI TTS, ElevenLabs | Paid, needs an API key | The skill must work with no key. Swap them into `tts.py` if a team wants them. |
| Remotion | Company licence for teams over a size limit | Heavy for a 30 second clip, and the licence needs a check per team. |
| `x11grab` as the default | LGPL or GPL, with ffmpeg | Needs a display. Playwright records headless. It stays as the desktop fallback. |
| One take cut at fixed anchors | n/a | A page that needs more steps has no named scene for them. See "Scenes, not one take". |

## Licences of what setup installs

`setup.sh` installs these on the machine that runs it. The skill ships none of them.

| Component | Licence |
| --- | --- |
| Playwright 1.65.2 and Chromium | Apache-2.0, and BSD-style for Chromium |
| kokoro-onnx 0.6.1 | MIT |
| Kokoro-82M v1.0 weights and voices | Apache-2.0 |
| espeak-ng, through espeakng-loader, and phonemizer, which kokoro-onnx uses to turn text into sounds | GPL-3.0 |
| onnxruntime | MIT |
| soundfile | BSD-3-Clause |
| ffmpeg | LGPL-2.1 or GPL, depending on the build |
| Tesseract | Apache-2.0 |

The videos you make are your own. The GPL parts run as tools on your machine, and their licence does not cover the videos they help make.

## Prior art

These projects shaped the lessons above. No code was copied from them.

- [aictrl-dev/skills `recording-product-demo`](https://github.com/aictrl-dev/skills) (MIT). Plan the shots first.
- [shlior7/demo-recorder](https://github.com/shlior7/demo-recorder) (MIT) and [michalklejdysz/pr-visuals](https://github.com/michalklejdysz/pr-visuals) (MIT). Record PR demos with Playwright.
- JetBrains Junie `/demo`. Look at frames before handing a video over.
