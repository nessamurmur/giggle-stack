# make-verification-video reference

## Scene script

A scene script is one JSON file. `fixture/sample.json` is a short example, and `fixture/long.json` is a 9-scene example that runs past 60 seconds.

Top-level fields:

| Field | Required | Meaning |
| --- | --- | --- |
| `title` | yes | Written to the MP4 `title` tag. |
| `serve` | one of `serve` or `base_url` | A folder, relative to the script, that the recorder serves on `127.0.0.1`. Folders serve their `index.html`, files get their real content type, and a missing path gets `404.html` with status 404. |
| `base_url` | one of `serve` or `base_url` | A running app or a public site, such as `http://localhost:3000`. |
| `synthetic` | no | Labels fixture footage in the video metadata. Otherwise the source includes the scheme, host and path, without credentials, query or fragment. |
| `voice` | no | A Kokoro voice. The default is `af_heart`. |
| `speed` | no | Speech rate. The default is `1.0`. |
| `speedup` | no | Speed factor for long waits. The default is 5. |
| `viewport` | no | `[width, height]`. The default is `[1280, 720]`. |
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
| `absent` | no | Text that must be gone at the same point. Check only text the OCR can read in the viewport. |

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

## Recording choices

- Change pacing in [timing.json](scripts/timing.json). Allow time for the viewer to read after both narration and action finish.
- Give each step its own scene so a failed check points to the right action. Keep text visible in the viewport. Use the top right for the speed badge.
- The page's Content-Security-Policy stays in force. A blocked action needs a fix in the app.
- If the recorder cannot find its sync frame, check [record.mjs](scripts/record.mjs) before repeating a real action. A failed recording can already have changed the app.
- Use `voice` to select another local Kokoro voice. Set `MVV_HOME` to change the install directory.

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
| One take cut at fixed anchors | n/a | Fixed cuts cannot identify the step that failed. |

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
