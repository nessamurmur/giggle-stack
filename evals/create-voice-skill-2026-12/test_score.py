"""Offline tests and sensitivity proof for evals/create-voice-skill-2026-12/score.py.

Run from the repo root: python3 -m unittest evals/create-voice-skill-2026-12/test_score.py -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCORE = os.path.join(HERE, "score.py")


def run_score(*args, stdin=None):
    return subprocess.run(
        [sys.executable, SCORE, *args],
        input=stdin,
        capture_output=True,
        text=True,
    )


AUTHORS = {
    "terse_docs": {
        "doc1.md": (
            "Run the build script first. Check exit status zero. If a file is missing, stop and print the path. "
            "Keep flags short. Read config from one JSON file. Do not fall back silently when a key is absent. "
            "Test the binary on a clean directory before release. Record the commit hash beside the log."
        ),
        "doc2.md": (
            "Install the package with one command. Verify the version line in stdout. When a hook fails, print the "
            "exact line and exit with code two. Keep rules in code, not prose. Run the suite from the repo root. "
            "Remove scratch files before commit. Push the branch only after all checks pass."
        ),
        "doc3.md": (
            "Open the manifest and check every relative path. Each skill lives in its own folder under skills. "
            "Pin the upstream commit in one file. Run the contract test after every update. Keep diffs small and "
            "easy to revert. Print the failing input when a parser rejects a body. Do not hide errors."
        ),
    },
    "formal_essays": {
        "e1.md": (
            "Although distributed consensus protocols guarantee safety under arbitrary message delays, operational "
            "reliability frequently deteriorates because engineering teams overlook asymmetric congestion across "
            "regional links; consequently, leader leases expire prematurely during routine maintenance windows. "
            "Furthermore, practitioners should examine tail latency percentiles rather than arithmetic averages "
            "whenever they calibrate election timeouts for production clusters."
        ),
        "e2.md": (
            "Whereas monolithic schema changes historically required extended maintenance windows, contemporary "
            "continuous deployment practices divide structural migrations into reversible phases; therefore, "
            "service owners introduce nullable columns, backfill existing records incrementally, and verify query "
            "plans prior to enforcing strict constraints. Nevertheless, such discipline demands explicit "
            "coordination between database administrators and application engineers throughout each release."
        ),
        "e3.md": (
            "Whenever asynchronous messaging topologies expand across organizational boundaries, diagnostic "
            "visibility deteriorates unless every producer propagates correlation identifiers consistently; "
            "otherwise, downstream operators observe elevated consumer lag without knowing which upstream "
            "workflow initiated the burst. Moreover, alert thresholds should reflect sustained business impact "
            "rather than transient bursts that inevitably erode on-call confidence."
        ),
    },
    "casual_blog": {
        "b1.md": (
            "Honestly, I've chased this caching bug way too many times, and it's never the key format! Look, "
            "I'm pretty sure we've all written a clever invalidation layer that looked great on Monday and blew "
            "up by Friday. Here's the thing, folks: I don't trust magic layers anymore. Turns out, I'd much "
            "rather keep my write path boring and sleep through the night!"
        ),
        "b2.md": (
            "Okay, so I can't stand giant quarterly launches because they're basically a stress test for my "
            "nerves! Honestly, I've shipped tiny pull requests for years, and it's super obvious why they work "
            "better for me. When something weird breaks, I'm looking at ten lines instead of ten thousand. "
            "Turns out, shipping small stuff before lunch makes everyone's week way calmer!"
        ),
        "b3.md": (
            "Look, I won't touch queue retry logic unless I've already got a dead-letter bucket ready to go! "
            "Honestly, it's super tempting to slap retries everywhere and hope nothing gets stuck, right? "
            "But I've watched poison pills loop all weekend, and I'm not doing that again. Here's the thing: "
            "I just count every failure loudly so my alerts fire before folks start complaining!"
        ),
    },
}


class EvalScorer(unittest.TestCase):
    def _write_corpora(self, root, mapping):
        for author, docs in mapping.items():
            sub = os.path.join(root, author)
            os.makedirs(sub, exist_ok=True)
            for fn, text in docs.items():
                with open(os.path.join(sub, fn), "w", encoding="utf-8") as f:
                    f.write(text)

    def test_sensitivity_passes_contrasting_authors_and_fails_indistinguishable_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            good_dir = os.path.join(tmp, "distinct")
            self._write_corpora(good_dir, AUTHORS)
            proc = run_score("sensitivity", good_dir, "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertTrue(report["passed"])
            self.assertEqual(report["burrows_accuracy"], 1.0)
            self.assertEqual(report["char4_accuracy"], 1.0)

            # Negative sensitivity check: identical styles across author folders must fail the gate.
            flat_dir = os.path.join(tmp, "indistinguishable")
            self._write_corpora(
                flat_dir,
                {
                    "author_x": {
                        "a.md": AUTHORS["terse_docs"]["doc1.md"],
                        "b.md": AUTHORS["terse_docs"]["doc2.md"],
                    },
                    "author_y": {
                        "a.md": AUTHORS["terse_docs"]["doc1.md"],
                        "b.md": AUTHORS["terse_docs"]["doc2.md"],
                    },
                },
            )
            bad_proc = run_score("sensitivity", flat_dir, "--format", "json")
            self.assertEqual(bad_proc.returncode, 1)
            bad_report = json.loads(bad_proc.stdout)
            self.assertFalse(bad_report["passed"])

    def test_score_attributes_matching_voice_catches_mismatch_memorization_and_tells(self):
        with tempfile.TemporaryDirectory() as tmp:
            heldout = os.path.join(tmp, "heldout")
            train = os.path.join(tmp, "train")
            self._write_corpora(heldout, AUTHORS)
            self._write_corpora(train, AUTHORS)

            matching_casual = (
                "Honestly, I've debugged enough flaky tests to know it's never the runner! Folks, "
                "I'm convinced every team has hit a sleep call that turned CI into a lottery. I don't want "
                "retries hiding my race conditions. Turns out, I just pass a fake clock and my builds stay green!"
            )
            proc = run_score(
                "score",
                "--heldout", heldout,
                "--train", train,
                "--target", "casual_blog",
                "-",
                "--format", "json",
                stdin=matching_casual,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            res = json.loads(proc.stdout)
            self.assertTrue(res["burrows_hit"])
            self.assertTrue(res["char4_hit"])
            self.assertGreater(res["burrows_margin"], 0)
            self.assertGreater(res["char4_margin"], 0)
            self.assertEqual(res["unslop_tells"], {})
            self.assertLess(res["memorization"]["length"], 6)

            copied_with_slop = (
                "Although distributed consensus protocols guarantee safety under arbitrary message delays, "
                "it is crucial to delve into the vibrant landscape and leverage this paradigm."
            )
            bad = run_score(
                "score",
                "--heldout", heldout,
                "--train", train,
                "--target", "formal_essays",
                "-",
                "--format", "json",
                stdin=copied_with_slop,
            )
            self.assertEqual(bad.returncode, 0, bad.stderr)
            bad_res = json.loads(bad.stdout)
            self.assertGreaterEqual(bad_res["memorization"]["length"], 10)
            self.assertIn("delve", bad_res["unslop_tells"])
            self.assertIn("crucial", bad_res["unslop_tells"])

    def test_audit_skill_enforces_quality_vs_style_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            clean_path = os.path.join(tmp, "clean.md")
            with open(clean_path, "w", encoding="utf-8") as f:
                f.write(
                    "---\nname: voice-dana\ndescription: Write blog posts in Dana's voice.\n---\n\n"
                    "# Dana's voice\n\n"
                    "Read pstack's `technical-writing` and `unslop` skills for writing quality.\n"
                    "Override em dashes (8.2 per 1k words across 80% of samples).\n"
                )
            ok = run_score("audit-skill", clean_path, "--format", "json")
            self.assertEqual(ok.returncode, 0, ok.stdout)
            self.assertTrue(json.loads(ok.stdout)["passed"])

            leaky_path = os.path.join(tmp, "leaky.md")
            private_sample = "/" + "Users" + "/alice/notes/post.md"
            with open(leaky_path, "w", encoding="utf-8") as f:
                f.write(
                    "# Missing frontmatter\n\n"
                    "Write so a tired engineer understands on the first read.\n"
                    "One document, one mode.\n"
                    f"Samples live at {private_sample}.\n"
                )
            fail = run_score("audit-skill", leaky_path, "--format", "json")
            self.assertEqual(fail.returncode, 1)
            report = json.loads(fail.stdout)
            self.assertFalse(report["passed"])
            joined = " | ".join(report["problems"])
            self.assertIn("frontmatter", joined)
            self.assertIn("technical-writing", joined)
            self.assertIn("copies technical-writing boilerplate", joined)
            self.assertIn("local home path", joined)

    def test_fetch_corpus_cleaning_and_split(self):
        sys.path.insert(0, HERE)
        import fetch_corpus

        wrapped = (
            "Header noise\n"
            "*** START OF THE PROJECT GUTENBERG EBOOK TEST ***\n"
            "First real paragraph with enough prose words to survive the paragraph filter cleanly here.\n\n"
            "    Indented quoted newspaper excerpt with enough words that should be dropped cleanly.\n\n"
            "Short verse line one\nShort verse line two\nShort verse line three\nShort verse line four\n\n"
            "Second real paragraph with _italic_ and [12] footnote marker stripped out cleanly here.\n"
            "*** END OF THE PROJECT GUTENBERG EBOOK TEST ***\n"
            "Footer noise\n"
        )
        body = fetch_corpus.strip_gutenberg_wrapper(wrapped)
        self.assertNotIn("Header noise", body)
        self.assertNotIn("Footer noise", body)

        cleaned = fetch_corpus.clean_chunk(body, drop_indented_quotes=True)
        self.assertIn("First real paragraph", cleaned)
        self.assertIn("Second real paragraph with italic and footnote marker", cleaned)
        self.assertNotIn("Indented quoted", cleaned)
        self.assertNotIn("Short verse line", cleaned)
        self.assertNotIn("[12]", cleaned)

        with tempfile.TemporaryDirectory() as tmp:
            essays = [(f"e-{i:02d}", f"Sample essay number {i} " * 20) for i in range(10)]
            total, n_train, n_held, _ = fetch_corpus.write_split(tmp, "demo", essays)
            self.assertEqual((total, n_train, n_held), (10, 7, 3))
            self.assertEqual(len(os.listdir(os.path.join(tmp, "train", "demo"))), 7)
            self.assertEqual(len(os.listdir(os.path.join(tmp, "heldout", "demo"))), 3)


if __name__ == "__main__":
    unittest.main()
