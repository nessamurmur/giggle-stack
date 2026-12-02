#!/usr/bin/env python3
"""Narrate each scene with Kokoro (local, CPU, Apache-2.0 weights). One WAV per sentence.
Usage: tts.py <script.json> <workdir>
Writes <workdir>/vo/<scene>-<n>.wav, vo/durations.json ({scene: [seconds, ...]}) and vo/sentences.json.
Run it before record.mjs: the recorder holds each scene until its narration is done."""
import json, os, re, sys, pathlib
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

script = json.load(open(sys.argv[1]))
vo = pathlib.Path(sys.argv[2]) / "vo"; vo.mkdir(parents=True, exist_ok=True)
models = pathlib.Path(os.environ.get("MVV_HOME", pathlib.Path.home() / ".cache/make-verification-video")) / "models"
k = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
durations, sentences = {}, {}
for sc in script["scenes"]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", " ".join(sc["say"].split())) if p.strip()]
    durations[sc["id"]], sentences[sc["id"]] = [], parts
    for n, text in enumerate(parts):
        samples, sr = k.create(text, voice=script.get("voice", "af_heart"), speed=script.get("speed", 1.0), lang="en-us")
        idx = np.where(np.abs(samples) > 0.01)[0]       # trim edge silence so caption timing is tight
        if len(idx): samples = samples[max(idx[0] - int(0.03 * sr), 0): idx[-1] + int(0.08 * sr)]
        sf.write(vo / f"{sc['id']}-{n}.wav", samples, sr)
        durations[sc["id"]].append(round(len(samples) / sr, 3))
json.dump(durations, open(vo / "durations.json", "w"), indent=1)
json.dump(sentences, open(vo / "sentences.json", "w"), indent=1)
print(f"narrated {sum(map(len, durations.values()))} sentences, {sum(map(sum, durations.values())):.1f} s of speech")
