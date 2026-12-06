#!/usr/bin/env python3
"""Cut, pace, narrate, caption, and mux. Usage: build.py <script.json> <workdir> <out.mp4> [--sha SHA]
Reads <workdir>/raw.webm, marks.json and vo/ (from record.mjs and tts.py). Writes <workdir>/timeline.json,
<out>.srt and <out>.jpg. Every cut point comes from the recorder's marks and the measured narration lengths,
so a rerun on the same inputs gives the same video."""
import json, pathlib, re, subprocess, sys, tempfile, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
T = json.load(open(HERE / "timing.json"))
# Where the burned-in caption and the speed badge are drawn. verify.py reads this same dict from timeline.json.
OVERLAY = {
    # A 45-word sentence wraps to four lines at this size. Each cue carries its own line_count.
    "caption": {"margin_l": 180, "margin_r": 180, "margin_v": 40, "font_size": 26, "box_pad": 9, "lines": 4},
    "badge": {"margin_right": 36, "y": 36, "font_size": 26, "box_pad": 12},
}

def caption_header(width, height):
    c = OVERLAY["caption"]
    return ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 0\n\n[V4+ Styles]\n" % (width, height) +
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            "Style: Default,DejaVu Sans,%d,&H00FFFFFF,&H00FFFFFF,&H20000000,&H00000000,1,0,0,0,100,100,0,0,3,%d,0,2,%d,%d,%d,1\n\n" % (
                c["font_size"], c["box_pad"], c["margin_l"], c["margin_r"], c["margin_v"]) +
            "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")

def caption_line_count(text, width, height):
    # Ask libass, the same renderer that burns the caption, how many lines this sentence wraps to.
    c = OVERLAY["caption"]
    with tempfile.TemporaryDirectory() as d:
        ass = pathlib.Path(d) / "c.ass"
        ass.write_text(caption_header(width, height) +
                       "Dialogue: 0,0:00:00.00,0:00:01.00,Default,,0,0,0,,%s\n" % text)
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=white:s=%dx%d" % (width, height),
             "-vf", "ass=filename=%s" % ass, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
            capture_output=True, check=True).stdout
    dark = [y for y in range(height) if raw[y * width:(y + 1) * width] and min(raw[y * width:(y + 1) * width]) < 80]
    if len(raw) != width * height or not dark:
        return 1
    box_h = dark[-1] - dark[0] + 1
    return max(1, round((box_h - 2 * c["box_pad"]) / c["font_size"]))

def badge_drawtext(font, speed):
    b = OVERLAY["badge"]
    return (f"drawtext=fontfile={font}:text='{speed}x speed':fontsize={b['font_size']}:fontcolor=white:"
            f"box=1:boxcolor=0x000000a0:boxborderw={b['box_pad']}:x=w-tw-{b['margin_right']}:y={b['y']}")

def public_base(url):
    parts = urllib.parse.urlsplit(url or "")
    if not parts.scheme or not parts.hostname:
        return url or ""
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    if parts.port is not None:
        host = f"{host}:{parts.port}"
    return f"{parts.scheme}://{host}{parts.path}"

def ass_filter():
    return "ass=filename=captions.ass"

def with_captions(chain):
    joiner = "" if str(chain).endswith("]") else ","
    return f"{chain}{joiner}{ass_filter()}[vout]"

def mux(work, args):
    subprocess.run(list(args), check=True, cwd=pathlib.Path(work).resolve())

def main():
    spath, work, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    sha = sys.argv[sys.argv.index("--sha") + 1] if "--sha" in sys.argv else ""
    S = json.load(open(spath)); M = json.load(open(work / "marks.json"))
    dur = json.load(open(work / "vo" / "durations.json")); sent = json.load(open(work / "vo" / "sentences.json"))
    FPS, SP, FADE = 30, S.get("speedup", T["speedup"]), T["fade"]
    W, H = M["viewport"]
    q = lambda t: round(t * FPS) / FPS                       # snap to the frame grid
    def run(cmd, cwd=None): subprocess.run(cmd, check=True, cwd=cwd)

    def color_at(t):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(work / "raw.webm"), "-frames:v", "1",
                              "-vf", "scale=1:1:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        return tuple(raw[:3]) if len(raw) >= 3 else (240, 240, 240)

    # 1. Timeline: each scene is real footage from start to end, with long waits sped up.
    scenes, t_out = [], 0.0
    n = len(M["scenes"])
    for i, (ms, sc) in enumerate(zip(M["scenes"], S["scenes"])):
        segs, r = [], q(ms["start"])
        for w in ms["waits"]:
            if w["end"] - w["start"] > T["speedup_min_wait"]:      # only a real, long wait earns a speed-up
                if q(w["start"]) > r: segs.append([r, q(w["start"]), 1])
                segs.append([q(w["start"]), q(w["end"]), SP]); r = q(w["end"])
        segs.append([r, q(ms["end"]), 1])
        def to_out(t, segs=segs, base=t_out):
            o = base
            for a, b, f in segs:
                if t <= b: return round(o + max(0, t - a) / f, 3)
                o += (b - a) / f
            return round(o, 3)
        frames_n = round(sum((b - a) / f for a, b, f in segs) * FPS)   # exact frame count, enforced in the graph below
        length = round(frames_n / FPS, 3)
        lead = T["lead_first"] if i == 0 else T["lead"]
        lines, t = [], t_out + lead
        for k, (text, d) in enumerate(zip(sent[sc["id"]], dur[sc["id"]])):
            lines.append({"wav": f"{sc['id']}-{k}.wav", "text": text, "start": round(t, 3), "end": round(t + d, 3),
                          "line_count": caption_line_count(text, W, H)}); t += d + T["gap"]
        fade_in, fade_out = (FADE if i > 0 else 0), (FADE if i < n - 1 else 0)
        act_end = to_out(ms["act_end"])
        scenes.append({
            "id": sc["id"], "chapter": sc.get("chapter", sc["id"].replace("-", " ").capitalize()),
            "raw": [ms["start"], ms["end"]], "segments": segs, "frames": frames_n,
            "start": round(t_out, 3), "end": round(t_out + length, 3), "fade_in": fade_in, "fade_out": fade_out,
            "act_start": to_out(ms["act_start"]), "act_end": act_end, "narration_end": lines[-1]["end"],
            "hold_start": round(max(act_end, lines[-1]["end"]), 3), "hold_end": round(t_out + length - fade_out, 3),
            "clicks": [{"t": to_out(c["t"]), "x": c["x"], "y": c["y"]} for c in ms["clicks"]],
            "waits": [{"start": to_out(w["start"]), "end": to_out(w["end"]), "raw_seconds": round(w["end"] - w["start"], 2),
                       "sped": w["end"] - w["start"] > T["speedup_min_wait"], "wait_text": w.get("wait_text")} for w in ms["waits"]],
            "expect": sc.get("expect", []), "absent": sc.get("absent", []), "lines": lines, "url": ms.get("url")})
        t_out += length
    total = round(t_out, 3)
    source = "synthetic fixture" if S.get("synthetic") else public_base(M.get("base", ""))
    chapters = total > T["chapters_over"]
    caption = dict(OVERLAY["caption"])
    caption["lines"] = max(line["line_count"] for s in scenes for line in s["lines"])
    tl = {"title": S["title"], "sha": sha, "source": source, "total": total, "chapters": chapters, "fps": FPS, "speedup": SP,
          "viewport": [W, H], "overlay": {"caption": caption, "badge": dict(OVERLAY["badge"])}, "timing": T, "scenes": scenes}

    # 2. Dip colour per boundary: the mean colour of the frames on both sides, so the dip never flashes black or white.
    dips = []
    for a, b in zip(scenes, scenes[1:]):
        c1, c2 = color_at(a["raw"][1] - 0.15), color_at(b["raw"][0] + 0.15)
        dips.append("0x%02X%02X%02X" % tuple((x + y) // 2 for x, y in zip(c1, c2)))
    tl["dips"] = dips
    json.dump(tl, open(work / "timeline.json", "w"), indent=1)

    # 3. Captions, one cue per sentence, timed from the measured audio.
    cues = [l for s in scenes for l in s["lines"]]
    for c, nxt in zip(cues, cues[1:] + [None]):
        c["cue_end"] = round(min(c["end"] + 0.15, nxt["start"] - 0.05) if nxt else c["end"] + 0.15, 3)
    def ts(s): return "%d:%02d:%05.2f" % (int(s // 3600), int(s % 3600 // 60), s % 60)
    def sts(s): return "%02d:%02d:%02d,%03d" % (int(s // 3600), int(s % 3600 // 60), int(s % 60), round(s % 1 * 1000) % 1000)
    ass = caption_header(W, H)
    ass += "".join(f"Dialogue: 0,{ts(c['start'])},{ts(c['cue_end'])},Default,,0,0,0,,{c['text']}\n" for c in cues)
    (work / "captions.ass").write_text(ass)
    out.with_suffix(".srt").write_text("".join(f"{i}\n{sts(c['start'])} --> {sts(c['cue_end'])}\n{c['text']}\n\n" for i, c in enumerate(cues, 1)))

    # 4. Voice track: place each sentence, then two-pass loudnorm to -16 LUFS, true peak -1.5 dBTP.
    ins, filt = [], []
    for i, c in enumerate(cues):
        ins += ["-i", str(work / "vo" / c["wav"])]
        filt.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.02,"
                    f"afade=t=out:st={c['end'] - c['start'] - 0.04:.3f}:d=0.04,adelay={int(c['start'] * 1000)}:all=1[v{i}]")
    filt.append("".join(f"[v{i}]" for i in range(len(cues))) +
                f"amix=inputs={len(cues)}:normalize=0:duration=longest,apad=whole_dur={total:.3f},atrim=0:{total:.3f}[m]")
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(filt), "-map", "[m]", str(work / "vo_raw.wav")])
    LN = "I=-16:TP=-1.5:LRA=11"
    p1 = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(work / "vo_raw.wav"), "-af", f"loudnorm={LN}:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1, re.S).group(0))
    run(["ffmpeg", "-y", "-v", "error", "-i", str(work / "vo_raw.wav"), "-af",
         f"loudnorm={LN}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
         f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000", "-ar", "48000", str(work / "vo.wav")])

    # 5. Picture: trim each segment, speed up long waits with a badge, dip between scenes, burn captions.
    font = subprocess.run(["fc-match", "-f", "%{file}", "DejaVu Sans:bold"], capture_output=True, text=True).stdout
    segs = [(si, a, b, f) for si, s in enumerate(scenes) for a, b, f in s["segments"]]
    g = [f"[0:v]fps={FPS},settb=AVTB,split={len(segs)}" + "".join(f"[r{k}]" for k in range(len(segs)))]
    for k, (si, a, b, f) in enumerate(segs):
        chain = f"[r{k}]trim={a:.4f}:{b:.4f},setpts=(PTS-STARTPTS)/{f}"
        if f != 1:
            chain += f",fps={FPS},{badge_drawtext(font, f)}"
        g.append(chain + f",scale=out_range=tv,format=yuv420p,setsar=1[g{k}]")
    for si, s in enumerate(scenes):
        ks = [k for k, x in enumerate(segs) if x[0] == si]
        chain = ("".join(f"[g{k}]" for k in ks) + f"concat=n={len(ks)}:v=1:a=0,fps={FPS},"
                 f"tpad=stop_mode=clone:stop_duration=2,trim=end_frame={s['frames']},setpts=PTS-STARTPTS")
        L = s["frames"] / FPS
        if s["fade_in"]: chain += f",fade=t=in:st=0:d={FADE}:color={dips[si - 1]}"
        if s["fade_out"]: chain += f",fade=t=out:st={L - FADE:.3f}:d={FADE}:color={dips[si]}"
        g.append(chain + f"[s{si}]")
    g.append(with_captions("".join(f"[s{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0"))
    raw = (work / "raw.webm").resolve()
    voice = (work / "vo.wav").resolve()
    out_abs = pathlib.Path(out).resolve()
    meta_args = []
    if chapters:
        meta = (work / "chapters.ffmeta").resolve()
        meta.write_text(";FFMETADATA1\n" + "".join(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(s['start'] * 1000)}\nEND={int(s['end'] * 1000)}\ntitle={s['chapter']}\n" for s in scenes))
        meta_args = ["-i", str(meta), "-map_metadata", "2", "-map_chapters", "2"]
    comment = f"source={source}" + (f"; head={sha}" if sha else "")
    mux(work, ["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-i", str(voice), *meta_args,
         "-filter_complex", ";".join(g), "-map", "[vout]", "-map", "1:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-maxrate", "3M", "-bufsize", "6M", "-pix_fmt", "yuv420p", "-color_range", "tv", "-profile:v", "high",
         "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart", "-t", f"{total:.3f}",
         "-metadata", f"title={S['title']}", "-metadata", f"comment={comment}", str(out_abs)])
    last = scenes[-1]
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{(last['hold_start'] + last['hold_end']) / 2:.2f}", "-i", str(out_abs), "-frames:v", "1", "-q:v", "3", str(out_abs.with_suffix(".jpg"))])
    print(f"built {out_abs} ({total:.1f} s, {n} scenes, chapters {'on' if chapters else 'off'})")

if __name__ == "__main__":
    main()
