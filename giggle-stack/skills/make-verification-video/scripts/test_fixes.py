#!/usr/bin/env python3
import json, os, pathlib, re, shutil, stat, subprocess, sys, tempfile, textwrap, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build import OVERLAY, badge_drawtext, caption_header, caption_line_count, mux, public_base, with_captions
from verify import badge_failure_detail, badge_ocr, caption_ocr, hold_frame_crop, match_text, norm


class PublicBase(unittest.TestCase):
    def test_drops_userinfo_query_and_fragment(self):
        raw = "https://user:tok@videos.example:8443/app/demo?access_token=secret#frag"
        got = public_base(raw)
        self.assertEqual(got, "https://videos.example:8443/app/demo")
        self.assertNotIn("tok", got)
        self.assertNotIn("secret", got)


class HoldCrop(unittest.TestCase):
    def test_ocr_uses_the_full_frame(self):
        self.assertEqual(hold_frame_crop(1280, 720), "2560:1440:0:0")


class TextMatch(unittest.TestCase):
    def test_non_english_and_symbol_needles_are_not_empty(self):
        self.assertTrue(match_text("報告完了", "報告完了"))
        self.assertTrue(match_text("saved ✓", "✓"))
        self.assertFalse(match_text("saved", "✓"))
        with self.assertRaises(ValueError):
            match_text("saved", "")

    def test_empty_expect_is_an_error(self):
        with self.assertRaises(ValueError):
            match_text("Report ready", "")
        with self.assertRaises(ValueError):
            match_text("Report ready", "...")


class CaptionsPath(unittest.TestCase):
    def test_punctuated_output_name(self):
        ass = textwrap.dedent("""\
            [Script Info]
            ScriptType: v4.00+
            PlayResX: 320
            PlayResY: 180
            [V4+ Styles]
            Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
            Style: Default,DejaVu Sans,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,10,10,10,1
            [Events]
            Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
            Dialogue: 0,0:00:00.00,0:00:00.20,Default,,0,0,0,,Hello
            """)
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            work = root / "work"
            work.mkdir()
            (work / "captions.ass").write_text(ass)
            raw = work / "raw.mp4"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x180:d=0.2",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", str(raw)],
                check=True)
            out = root / "Demo, it's 2.mp4"
            graph = with_captions("[0:v]")
            self.assertIn("captions.ass", graph)
            self.assertNotIn(str(work), graph)
            mux(work, ["ffmpeg", "-y", "-v", "error", "-i", str(raw.resolve()),
                       "-filter_complex", graph, "-map", "[vout]",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out.resolve())])
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 0)


class VenvRepair(unittest.TestCase):
    def test_recreates_venv_when_pip_is_missing(self):
        setup = HERE.parent / "setup.sh"
        text = setup.read_text()
        start = text.find("ensure_kokoro_venv()")
        end = text.find("\n}\n", start)
        self.assertGreater(start, -1, "ensure_kokoro_venv is missing")
        fn = text[start:end + 3]
        self.assertIn("-m pip", fn)
        self.assertNotIn("bin/pip", fn)
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            home = root / "mvv"
            bindir = home / "venv" / "bin"
            bindir.mkdir(parents=True)
            py = bindir / "python"
            py.write_text("#!/bin/sh\nif [ \"$1\" = -m ] && [ \"$2\" = pip ]; then exit 1; fi\nexit 0\n")
            py.chmod(py.stat().st_mode | stat.S_IEXEC)
            log = root / "log"
            fake = root / "python3"
            fake.write_text(
                "#!/bin/sh\n"
                f"printf '%s\\n' \"$*\" >> {log}\n"
                "if [ \"$1\" = -m ] && [ \"$2\" = venv ]; then\n"
                "  mkdir -p \"$3/bin\"\n"
                "  printf '%s\\n' '#!/bin/sh' 'exit 0' > \"$3/bin/python\"\n"
                "  chmod +x \"$3/bin/python\"\n"
                "fi\n"
                "exit 0\n")
            fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
            env = os.environ.copy()
            env["PATH"] = f"{root}:{env.get('PATH', '')}"
            script = f"""
set -uo pipefail
H={home}
missing=()
say() {{ :; }}
{fn}
ensure_kokoro_venv
"""
            subprocess.run(["bash", "-c", script], check=True, env=env)
            self.assertIn("-m venv", log.read_text())

    def test_leaves_a_working_venv_alone(self):
        setup = HERE.parent / "setup.sh"
        text = setup.read_text()
        start = text.find("ensure_kokoro_venv()")
        end = text.find("\n}\n", start)
        fn = text[start:end + 3]
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            home = root / "mvv"
            bindir = home / "venv" / "bin"
            bindir.mkdir(parents=True)
            py = bindir / "python"
            py.write_text("#!/bin/sh\nexit 0\n")
            py.chmod(py.stat().st_mode | stat.S_IEXEC)
            log = root / "log"
            log.write_text("")
            fake = root / "python3"
            fake.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> {log}\nexit 0\n")
            fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
            env = os.environ.copy()
            env["PATH"] = f"{root}:{env.get('PATH', '')}"
            script = f"""
set -uo pipefail
H={home}
missing=()
say() {{ :; }}
{fn}
ensure_kokoro_venv
"""
            subprocess.run(["bash", "-c", script], check=True, env=env)
            self.assertNotIn("venv", log.read_text())


def _fn(name):
    text = (HERE.parent / "setup.sh").read_text()
    start = text.find(name + "()")
    end = text.find("\n}\n", start)
    assert start > -1, name + " is missing"
    return text[start:end + 3]


class Platform(unittest.TestCase):
    def test_other_os_exits(self):
        fn = _fn("require_linux")
        bad = subprocess.run(["bash", "-c", f"{fn}\nrequire_linux Darwin"], capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("Linux (Debian or Ubuntu) only", bad.stderr)
        ok = subprocess.run(["bash", "-c", f"{fn}\nrequire_linux Linux"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)

    def test_node_18_is_rejected(self):
        fn = _fn("require_node")
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            node = root / "node"
            node.write_text("#!/bin/sh\nif [ \"$1\" = -v ]; then echo v18.20.8; exit 0; fi\nif [ \"$1\" = -p ]; then echo 18; exit 0; fi\nexit 0\n")
            node.chmod(node.stat().st_mode | stat.S_IEXEC)
            bad = subprocess.run(["bash", "-c", f"{fn}\nrequire_node {node}"], capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("Node.js 20", bad.stderr)
            good = root / "node20"
            good.write_text("#!/bin/sh\nif [ \"$1\" = -v ]; then echo v22.0.0; exit 0; fi\nif [ \"$1\" = -p ]; then echo 22; exit 0; fi\nexit 0\n")
            good.chmod(good.stat().st_mode | stat.S_IEXEC)
            ok = subprocess.run(["bash", "-c", f"{fn}\nrequire_node {good}"], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)


class OutputName(unittest.TestCase):
    def test_rejects_a_dash_and_a_missing_extension(self):
        script = HERE / "make_video.sh"
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            precious = root / "my.work" / "precious.txt"
            precious.parent.mkdir()
            precious.write_text("keep")
            scenes = root / "scenes.json"
            scenes.write_text("{}")
            missing = subprocess.run(["bash", str(script), str(scenes), str(root / "my.dir" / "demo")], capture_output=True, text=True)
            self.assertNotEqual(missing.returncode, 0)
            self.assertTrue(precious.is_file())
            self.assertIn(".mp4", missing.stderr)
            dashed = subprocess.run(["bash", str(script), str(scenes), "-out.mp4"], capture_output=True, text=True)
            self.assertNotEqual(dashed.returncode, 0)
            self.assertIn("dash", dashed.stderr.lower())


class SampleBuild(unittest.TestCase):
    def test_sample_json_passes_every_check(self):
        home = pathlib.Path(os.environ.get("MVV_HOME", pathlib.Path.home() / ".cache" / "make-verification-video"))
        missing = [label for label, path in (
            ("kokoro model", home / "models" / "kokoro-v1.0.onnx"),
            ("speech venv", home / "venv" / "bin" / "python"),
            ("playwright", home / "node_modules" / "playwright" / "index.mjs"),
        ) if not path.exists()]
        for cmd in ("node", "ffmpeg", "ffprobe", "tesseract"):
            if subprocess.run(["bash", "-lc", f"command -v {cmd}"], capture_output=True).returncode != 0:
                missing.append(cmd)
        if missing:
            reason = "toolchain is absent (%s). Run setup.sh." % ", ".join(missing)
            print(reason)
            self.skipTest(reason)
        skill = HERE.parent
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "sample.mp4"
            run = subprocess.run(
                ["bash", str(HERE / "make_video.sh"), str(skill / "fixture" / "sample.json"), str(out), "abc1234"],
                cwd=skill, capture_output=True, text=True, timeout=300,
            )
            self.assertEqual(run.returncode, 0, run.stdout + "\n" + run.stderr)
            report = json.loads((pathlib.Path(d) / "sample.verify.json").read_text())
            self.assertGreater(report["total"], 0)
            self.assertEqual(report["passed"], report["total"])
            self.assertTrue(all(item["ok"] for item in report["results"]))


LONG = "The report lists widgets, gadgets, and gizmos, with a total for each."


def _hit(got, line):
    want = norm(line).split()
    have = norm(got).split()
    return sum(word in have for word in want) / len(want)


class BurnedInText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [cmd for cmd in ("ffmpeg", "tesseract", "fc-match") if shutil.which(cmd) is None]
        if missing:
            raise unittest.SkipTest("toolchain is absent (%s)." % ", ".join(missing))
        cls.font = subprocess.check_output(["fc-match", "-f", "%{file}", "DejaVu Sans:bold"], text=True).strip()
        cls.w, cls.h = 1280, 720

    def _encode(self, filters, color):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            mp4 = root / "f.mp4"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={self.w}x{self.h}:d=0.3",
                 "-vf", ",".join(filters), "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p", str(mp4)],
                check=True, cwd=root)
            raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-ss", "0.15", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                capture_output=True, check=True).stdout
        self.assertEqual(len(raw), self.w * self.h)
        return raw

    def _with_caption(self, filters, color, text=LONG):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "cap.ass").write_text(
                caption_header(self.w, self.h) +
                f"Dialogue: 0,0:00:00.00,0:00:01.00,Default,,0,0,0,,{text}\n")
            raw = self._encode([*filters, f"ass={root / 'cap.ass'}"], color)
        return raw

    def _assert_caption(self, raw, text=LONG):
        got = caption_ocr(raw, self.w, self.h, OVERLAY["caption"])
        self.assertGreaterEqual(_hit(got, text), 0.8, got)

    def test_overlay_is_the_draw_rectangle(self):
        self.assertEqual(OVERLAY["caption"]["margin_v"], 40)
        badge = badge_drawtext(self.font, 5)
        self.assertIn("x=w-tw-%d" % OVERLAY["badge"]["margin_right"], badge)
        self.assertIn(":y=%d" % OVERLAY["badge"]["y"], badge)
        self.assertEqual(OVERLAY["badge"]["y"], 36)
        self.assertEqual(OVERLAY["badge"]["margin_right"], 36)

    def test_caption_on_a_light_sidebar(self):
        raw = self._with_caption([
            f"drawbox=x=0:y=0:w=236:h={self.h}:color=0xf8fafc:t=fill",
            f"drawtext=fontfile={self.font}:text='Settings':fontsize=19:fontcolor=0x1c2330:x=28:y={self.h - 70}",
        ], "0xeef1f7")
        self._assert_caption(raw)

    def test_caption_on_a_near_black_page(self):
        raw = self._with_caption([
            f"drawbox=x=0:y=0:w=236:h={self.h}:color=0x030712:t=fill",
            f"drawtext=fontfile={self.font}:text='Example Team':fontsize=15:fontcolor=0xe8eef9:x=28:y={self.h - 52}",
        ], "0x030712")
        self._assert_caption(raw)

    def test_caption_over_a_dark_footer(self):
        raw = self._with_caption([
            f"drawbox=x=0:y={self.h - 64}:w={self.w}:h=64:color=0x111827:t=fill",
        ], "0xeef1f7")
        self._assert_caption(raw)

    def test_badge_on_a_light_page(self):
        raw = self._encode([
            badge_drawtext(self.font, 5),
            "drawbox=x=980:y=96:w=260:h=48:color=0x111827:t=fill",
            f"drawtext=fontfile={self.font}:text='OFFLINE':fontsize=26:fontcolor=white:x=1020:y=104",
        ], "white")
        got = badge_ocr(raw, self.w, self.h, OVERLAY["badge"])
        self.assertIn("5xspeed", re.sub(r"\s+", "", got.lower()), got)
        self.assertNotIn("offline", norm(got))

    def test_badge_over_a_dark_header(self):
        raw = self._encode([
            f"drawbox=x=0:y=0:w={self.w}:h=88:color=0x0f172a:t=fill",
            f"drawtext=fontfile={self.font}:text='Notifications':fontsize=26:fontcolor=white:x=700:y=36",
            badge_drawtext(self.font, 5),
        ], "0xeef1f7")
        got = badge_ocr(raw, self.w, self.h, OVERLAY["badge"])
        self.assertIn("5xspeed", re.sub(r"\s+", "", got.lower()), got)
        self.assertNotIn("notification", norm(got))

    def test_wrapped_caption_keeps_the_first_line(self):
        # The same sentence the wrap check uses. 30 words is three lines and 45 is four.
        base = ("On the Reports page press Generate report and wait for the build to finish "
                "then read the three items in the table and check that the totals match the "
                "numbers in the cards above it before you move on to the next step of the demo "
                "here and then open Settings to turn on the weekly digest").split()
        for n, lines in ((30, 3), (45, 4)):
            text = " ".join(base[:n])
            self.assertEqual(caption_line_count(text, self.w, self.h), lines, text)
            raw = self._with_caption([], "0xf6f7f9", text)
            box = dict(OVERLAY["caption"], lines=lines)
            got = caption_ocr(raw, self.w, self.h, box)
            self.assertGreaterEqual(_hit(got, text), 0.8, "%d words read %r" % (n, got))

    def test_missing_badge_names_what_was_read(self):
        raw = self._encode([
            f"drawbox=x=0:y=0:w={self.w}:h=88:color=0x0f172a:t=fill",
            f"drawtext=fontfile={self.font}:text='Reports':fontsize=28:fontcolor=white:x=48:y=28",
            f"drawtext=fontfile={self.font}:text='Alerts':fontsize=26:fontcolor=white:x=700:y=36",
        ], "0xeef1f7")
        got = badge_ocr(raw, self.w, self.h, OVERLAY["badge"])
        self.assertNotIn("5xspeed", re.sub(r"\s+", "", got.lower()))
        self.assertEqual(badge_failure_detail(got), "read '' in the top-right band")


if __name__ == "__main__":
    unittest.main()
