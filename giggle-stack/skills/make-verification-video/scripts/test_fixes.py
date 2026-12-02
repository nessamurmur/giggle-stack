#!/usr/bin/env python3
"""Checks for the review fixes that do not need a browser or a speech model."""
import os, pathlib, stat, subprocess, sys, tempfile, textwrap, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build import ass_filter, burn_captions, public_base
from verify import hold_frame_crop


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
            self.assertIn("captions.ass", ass_filter())
            self.assertNotIn(str(work), ass_filter())
            src = (HERE / "build.py").read_text()
            self.assertIn("{ass_filter()}", src)
            self.assertIn("cwd=work.resolve()", src)
            self.assertNotIn("ass=filename={work", src)
            burn_captions(work, raw, out)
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


if __name__ == "__main__":
    unittest.main()
