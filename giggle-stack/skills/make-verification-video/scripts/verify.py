#!/usr/bin/env python3
"""Independent checks on a finished video. Usage: verify.py <video.mp4> <workdir>
Measures the MP4 itself (ffprobe, EBU R128 loudness, silence detection, OCR, pixel sampling) and compares it
with <workdir>/timeline.json and the .srt sidecar. Writes <workdir>/verify.json. Exits 1 if any check fails.
A check that crashes is recorded as a failure with the error, so one bad input never hides the others."""
import json, pathlib, re, statistics, subprocess, sys, tempfile, traceback, unicodedata

def hold_frame_crop(w, h):
    return f"{w * 2}:{h * 2}:0:0"

def norm(s):
    s = unicodedata.normalize("NFKC", "" if s is None else str(s)).lower().replace("’", "").replace("'", "")
    kept = []
    for ch in s:
        if ch.isalnum() or ch.isspace() or unicodedata.category(ch).startswith("S"):
            kept.append(ch)
        else:
            kept.append(" ")
    return " ".join("".join(kept).split())

def match_text(haystack, needle):
    want = norm(needle)
    if not want:
        raise ValueError(f"{needle!r} is empty after normalising")
    return want in norm(haystack)

def main():
    import numpy as np          # the OCR helpers need numpy; the module must still import without it for test_fixes.py
    video, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    tl = json.load(open(work / "timeline.json")); T = tl["timing"]; W, H = tl["viewport"]
    results, facts = [], {}
    def check(name, ok, detail=""):
        results.append({"check": name, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + " :: " + str(detail)[:300])
    def section(fn):
        try: fn()
        except Exception as e:
            check(f"{fn.__name__} ran", False, f"{type(e).__name__}: {e} @ {traceback.extract_tb(e.__traceback__)[-1].lineno}")
        return fn
    def sh(*a, binary=False): return subprocess.run(a, capture_output=True, text=not binary)
    scenes = tl["scenes"]
    cues_tl = [l for s in scenes for l in s["lines"]]
    P = json.loads(sh("ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", "-show_chapters", str(video)).stdout or "{}")
    dur = float(P.get("format", {}).get("duration", 0)); facts["duration"] = dur
    speech = []

    @section
    def container():
        st = P.get("streams", [])
        v = next((s for s in st if s["codec_type"] == "video"), None); a = next((s for s in st if s["codec_type"] == "audio"), None)
        check(f"video is h264 {W}x{H} yuv420p", v and (v["codec_name"], v["width"], v["height"], v["pix_fmt"]) == ("h264", W, H, "yuv420p"),
              v and (v["codec_name"], v["width"], v["height"], v["pix_fmt"]))
        check("audio track is AAC 48 kHz stereo", a and (a["codec_name"], a["sample_rate"], a["channels"]) == ("aac", "48000", 2),
              a and (a["codec_name"], a["sample_rate"], a["channels"]))
        check("duration matches timeline (0.2 s)", abs(dur - tl["total"]) < 0.2, f"{dur:.2f} s vs {tl['total']:.2f} s")
        check("duration 15..120 s", 15 <= dur <= 120, f"{dur:.1f} s")
        size = int(P["format"]["size"]); check("size under 20 MB", size < 20e6, f"{size / 1e6:.2f} MB")
        head = open(video, "rb").read(1 << 17); mo, md = head.find(b"moov"), head.find(b"mdat")
        check("faststart (moov before mdat)", mo != -1 and (md == -1 or mo < md), f"moov@{mo} mdat@{md}")
        ch = [c["tags"].get("title") for c in P.get("chapters", [])]
        want = dur > T["chapters_over"]
        check(f"chapters {'embedded' if want else 'absent'} ({'over' if want else 'at or under'} {T['chapters_over']} s)",
              (ch == [s["chapter"] for s in scenes]) if want else not ch, ch)
        tags = P["format"].get("tags", {}); comment = tags.get("comment", "")
        check("metadata names the source" + (" and head SHA" if tl["sha"] else ""),
              f"source={tl['source']}" in comment and (not tl["sha"] or f"head={tl['sha']}" in comment), comment)
        check("real footage is not labelled synthetic", tl["source"] == "synthetic fixture" or "synthetic" not in comment.lower(), comment)

    @section
    def loudness():
        r = sh("ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-").stderr
        summ = r[r.rindex("Summary:"):]
        I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1)); TP = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ).group(1))
        facts.update(integrated_lufs=I, true_peak_dbtp=TP)
        check("integrated loudness -16 +/-1 LUFS", abs(I + 16) <= 1.0, f"{I} LUFS")
        check("no clipping (true peak <= -1.0 dBTP)", TP <= -1.0, f"{TP} dBTP")

    @section
    def speech_and_captions():
        s = sh("ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a:0", "-af", "silencedetect=n=-40dB:d=0.2", "-f", "null", "-").stderr
        starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", s)]; ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", s)]
        ends += [dur] * (len(starts) - len(ends)); t = 0.0
        for a, b in zip(starts, ends):
            if a - t > 0.1: speech.append((round(t, 3), round(a, 3)))
            t = b
        if dur - t > 0.1: speech.append((round(t, 3), round(dur, 3)))
        facts["speech"] = speech
        cues = []
        for blk in video.with_suffix(".srt").read_text().strip().split("\n\n"):
            m = re.search(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)\n(.*)", blk, re.S); g = list(map(int, m.groups()[:8]))
            cues.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, m.group(9).strip()))
        own = [[sp for sp in speech if c[0] - 0.3 <= sp[0] < c[1]] for c in cues]
        check("audible speech under every caption, none outside", all(own) and sum(map(len, own)) == len(speech),
              f"{[len(o) for o in own]} segments per cue, {len(speech)} total")
        if all(own):
            off = [round(abs(o[0][0] - c[0]), 3) for o, c in zip(own, cues)]
            check("caption starts within 0.25 s of its speech", max(off) <= 0.25, off)
        for sc in scenes:   # measured narration end per scene, from the audio
            mine = [sp for sp in speech if sc["start"] <= sp[0] < sc["end"]]
            sc["measured_narration_end"] = max((b for _, b in mine), default=None)
        words = sum(len(c[2].split()) for c in cues); facts["words"] = words
        if dur <= 60: check("narration 15..45 words", 15 <= words <= 45, words)
        else: check("narration at most 1.8 words per second", words / dur <= 1.8, f"{words} words / {dur:.0f} s")
        gaps = [round(b[0] - a[1], 2) for a, b in zip(speech, speech[1:])] + ([round(speech[0][0], 2)] if speech else [])
        check("no silent stretch over 5 s", speech and max(gaps) <= 5.0, f"longest {max(gaps) if gaps else None} s")

    @section
    def pacing():
        holds = {}
        for sc in scenes:
            L = round(sc["end"] - sc["start"], 2)
            check(f"scene '{sc['id']}' lasts at least {T['min_scene']} s", L >= T["min_scene"] - 0.02, f"{L} s")
            ne = sc.get("measured_narration_end") or sc["narration_end"]
            hold = round(sc["hold_end"] - max(sc["act_end"], ne), 2); holds[sc["id"]] = hold
            check(f"scene '{sc['id']}' narration ends before its cut", ne < sc["hold_end"], f"speech ends {ne:.2f}, cut starts {sc['hold_end']:.2f}")
            check(f"scene '{sc['id']}' holds the final state {T['min_hold']}+ s after action and narration", hold >= T["min_hold"] - 0.02, f"{hold} s")
        facts["holds"] = holds
        last = scenes[-1]; ends = max(last["act_end"], last.get("measured_narration_end") or 0)
        check("ends on a held final state, no long silent tail (2.0..3.6 s)", 1.98 <= dur - ends <= 3.6, f"{dur - ends:.2f} s after the last action or word")

    def frame(t, vf, pix="gray", size=None):
        with tempfile.TemporaryDirectory() as d:
            if pix == "png":
                f = f"{d}/f.png"; sh("ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", vf, f)
                return f, open(f, "rb").read()
        return sh("ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-pix_fmt", pix, "-", binary=True).stdout
    def ocr(t, crop):
        with tempfile.TemporaryDirectory() as d:
            f = f"{d}/f.png"
            sh("ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={W*2}:{H*2}:flags=lanczos,crop={crop},format=gray", f)
            return sh("tesseract", f, "-", "--psm", "4").stdout

    def dark_of(a):
        return a < min(110, a.mean() * 0.7)             # caption and badge boxes are near-black on any page colour

    def max_run(r):
        best = cur = 0
        for v in r:
            cur = cur + 1 if v else 0; best = max(best, cur)
        return best

    def ocr_img(img, psm):
        img = np.pad(img, 20, constant_values=255).repeat(2, 0).repeat(2, 1)
        with tempfile.TemporaryDirectory() as d:
            f = f"{d}/o.pgm"
            open(f, "wb").write(b"P5 %d %d 255\n" % (img.shape[1], img.shape[0]) + img.tobytes())
            return sh("tesseract", f, "-", "--psm", str(psm)).stdout

    def caption_ocr(t):
        band = 200
        raw = frame(t, f"crop={W}:{band}:0:{H - band},format=gray", "gray")
        a = np.frombuffer(raw, np.uint8).reshape(band, W).astype(int)
        dark = dark_of(a)
        thick = dark.copy()                                  # letters punch holes in a row; close gaps up to ~6 px
        for _ in range(3):
            thick[:, 1:] |= dark[:, :-1]; thick[:, :-1] |= dark[:, 1:]
        center = W // 2
        def box_run(r):                                      # the centred caption box always straddles the middle column
            if not r[center]: return False
            x0 = center
            while x0 > 0 and r[x0 - 1]: x0 -= 1
            x = center
            while x < W and r[x]: x += 1
            return x - x0 >= 80
        cand = [box_run(r) for r in thick]
        ys = [y for y, c in enumerate(cand) if c]
        clusters = []                                          # rows through the letters break the run, so join rows less than 40 apart
        for y in ys:
            if clusters and y - clusters[-1][-1] < 40: clusters[-1].append(y)
            else: clusters.append([y])
        clusters = [c for c in clusters if len(c) >= 8 and c[-1] < band - 1]  # reaching the last row is a footer, not a caption
        if not clusters: return ""
        best = max(clusters, key=len); y0, y1 = best[0], best[-1]
        chrome = dark.mean(0) > 0.9                          # a column dark through the whole band is chrome, e.g. a sidebar
        cols = (dark[y0:y1 + 1].mean(0) > 0.25) & ~chrome    # letters lighten a column; the box is still dark in most rows
        cx = center
        if not cols[cx]:                                     # a dense letter can sit on the middle column; start from the nearest box column
            near = [x for x in range(max(0, cx - 60), min(W, cx + 60)) if cols[x]]
            if not near: return ""
            cx = min(near, key=lambda x: abs(x - cx))
        x1 = x0 = cx
        while x1 + 1 < W and cols[x1 + 1]: x1 += 1
        while x0 > 0 and cols[x0 - 1]: x0 -= 1
        if x1 - x0 < 40: return ""
        box = a[y0:y1 + 1, x0:x1 + 1]
        return ocr_img(np.where(box > 150, 0, 255).astype(np.uint8), 6)

    def badge_ocr(t):
        band = 160
        raw = frame(t, f"crop={W}:{band}:0:0,format=gray", "gray")
        a = np.frombuffer(raw, np.uint8).reshape(band, W).astype(int)
        zone = a[:, W // 2:]                                 # the badge is drawn in the top-right corner
        dark = dark_of(zone)
        rows = [y for y, r in enumerate(dark) if max_run(r) >= 40]
        if not rows: return ""
        y0, y1 = rows[0], rows[-1]
        xs = np.where(dark[y0:y1 + 1].mean(0) > 0.25)[0]
        if not len(xs): return ""
        box = zone[y0:y1 + 1, xs[0]:xs[-1] + 1]
        return ocr_img(np.where(box > 150, 0, 255).astype(np.uint8), 6)

    @section
    def transitions():
        dips = []
        for a, b in zip(scenes, scenes[1:]):
            length = round(a["fade_out"] + b["fade_in"], 2)
            sds = [statistics.pstdev(px) for px in (frame(a["end"] + d / tl["fps"], "scale=64:36:flags=area") for d in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)) if px]
            sd = round(min(sds), 2) if sds else None
            dips.append({"at": a["end"], "seconds": length, "mid_frame_stddev": sd})
            check(f"transition at {a['end']:.2f} s is a 0.6..0.8 s dip", 0.6 <= length <= 0.8, f"{length} s")
            check(f"transition at {a['end']:.2f} s passes through a plain frame (no double image)", sd is not None and sd < 8, f"luma stddev {sd}")
        facts["transitions"] = dips

    @section
    def screen_states():
        for sc in scenes:
            t = (sc["hold_start"] + sc["hold_end"]) / 2
            txt = ocr(t, hold_frame_crop(W, H)); n = norm(txt)
            if re.search(r"head [0-9a-f]{7}", txt.lower()): check(f"no debug SHA badge on screen @{t:.1f}s", False, txt[:80])
            for e in sc["expect"]:
                try: ok, detail = match_text(txt, e), n[:300]
                except ValueError as err: ok, detail = False, str(err)
                check(f"'{sc['id']}' @{t:.1f}s shows '{e}'", ok, detail)
            for e in sc["absent"]:
                try: ok, detail = not match_text(txt, e), ""
                except ValueError as err: ok, detail = False, str(err)
                check(f"'{sc['id']}' @{t:.1f}s does not show '{e}'", ok, detail)
        for c in cues_tl:
            t = (c["start"] + c["end"]) / 2; got = norm(caption_ocr(t)).split(); want = norm(c["text"]).split()
            hit = sum(w in got for w in want) / len(want)
            check(f"burned-in caption @{t:.1f}s matches its line", hit >= 0.8, f"{hit:.0%} of words read")

    def pink(px):
        return sum(1 for i in range(0, len(px) - 2, 3) if px[i] > 190 and px[i + 1] < 150 and px[i + 2] > 80 and px[i] - px[i + 1] > 80)
    @section
    def clicks():
        n = 0
        for sc in scenes:
            for c in sc["clicks"]:
                n += 1; x, y = int(c["x"]), int(c["y"])
                crop = f"crop=140:140:{max(0, min(W - 140, x - 70))}:{max(0, min(H - 140, y - 70))}"
                during = max(pink(frame(c["t"] + d, crop, "rgb24")) for d in (0.05, 0.12, 0.2, 0.28, 0.36, 0.45))
                before = pink(frame(max(0, c["t"] - 0.6), crop, "rgb24"))
                check(f"click ripple visible @{c['t']:.2f}s ({x},{y})", during >= 40 and during > 3 * before + 5, f"{during} ripple px vs {before} before")
        check("at least one click is shown", n > 0, f"{n} clicks")

    @section
    def waits():
        for sc in scenes:
            for w in sc["waits"]:
                if not w["sped"]: continue
                t = (w["start"] + w["end"]) / 2
                check(f"sped-up wait @{t:.1f}s was over {T['speedup_min_wait']} s", w["raw_seconds"] > T["speedup_min_wait"], f"{w['raw_seconds']} s raw")
                check(f"sped-up wait @{t:.1f}s carries a speed badge", f"{tl['speedup']}xspeed" in re.sub(r"\s+", "", badge_ocr(t).lower()), "")
                if w.get("wait_text"):
                    check(f"sped-up wait @{t:.1f}s shows '{w['wait_text']}'", norm(w["wait_text"]) in norm(ocr(t, f"{W*2}:{int(H*2*0.86)}:0:0")), "")

    @section
    def dead_frames():
        b = sh("ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "blackdetect=d=0.1:pix_th=0.05", "-an", "-f", "null", "-").stderr
        check("no black frames", "black_start" not in b, "")
        fz = sh("ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "freezedetect=n=-55dB:d=1.0", "-an", "-f", "null", "-").stderr
        fs = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", fz)]; fe = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", fz)]
        fe += [dur] * (len(fs) - len(fe))
        # Fine: narration, planned holds, the look before the first action, and the cursor travelling to a click
        # (a moving cursor alone is too small for freezedetect to count as motion).
        ok = ([(a - 0.4, b + 0.4) for a, b in speech] + [(s["hold_start"], s["end"]) for s in scenes]
              + [(s["start"], s["act_start"] + 0.3) for s in scenes]
              + [(c["t"] - T["move_max"] - T["pre_click"], c["t"] + 0.6) for s in scenes for c in s["clicks"]])
        def unexplained(s0, e0):
            t, tot = s0, 0.0
            for a, b in sorted(ok):
                if b <= t: continue
                if a >= e0: break
                tot += max(0, a - t); t = max(t, b)
            return tot + max(0, e0 - t)
        dead = [(round(a, 2), round(b, 2), round(unexplained(a, b), 2)) for a, b in zip(fs, fe)]
        check("no still picture over 1 s that is not a narrated moment or a planned hold", all(u <= 1.0 for *_, u in dead), dead)

    json.dump({"video": str(video), "facts": facts, "passed": sum(r["ok"] for r in results), "total": len(results), "results": results},
              open(work / "verify.json", "w"), indent=1)
    bad = [r for r in results if not r["ok"]]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
