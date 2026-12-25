"""Behavior tests for giggle-stack/skills/create-voice-skill/scripts/stylometry.py.

Run from the repo root: python3 -m unittest tests/test_stylometry.py -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPT = os.path.join(ROOT, "giggle-stack", "skills", "create-voice-skill", "scripts", "stylometry.py")


def run_cli(*args, stdin=None):
    return subprocess.run(
        [sys.executable, SCRIPT, *args],
        input=stdin,
        capture_output=True,
        text=True,
    )


VOICE_A_SAMPLES = {
    "post-1.md": """---
title: Caching notes
---

# Why caches fail

Look, I've seen this bug ten times — and it's never the cache key. Honestly, we're usually fighting stale invalidation paths. Here's the thing: when a writer updates one table and forgets the side index, readers get weird ghosts.

I don't trust clever layers here. Keep the write path boring — seriously, boring code wins every time. You'll thank yourself at 2 AM!

> "Premature optimization is the root of all evil." — Someone else's quote with semicolons; ignore this entirely.

```python
# Code should not skew prose metrics; semicolons; cruft;
def never_counted():
    return "delve crucial leverage"
```

Turns out, a plain TTL solves most of this stuff. Isn't that wild?
""",
    "post-2.md": """# On small releases

Honestly, I can't stand giant quarterly launches — they're a recipe for panic. I've shipped small diffs for years, and it's pretty obvious why they work. When something breaks, you know which commit did it!

Here's the thing: folks think small releases slow them down — nope, they speed up review. I'd rather merge three tiny PRs before lunch than sit on one monster branch. Turns out, reviewers catch real bugs when the diff fits on one screen.

So cut the batch size. Ship today, watch the graph, and fix what's weird!
""",
    "post-3.md": """# Debugging queues

Look, queues don't magically make a system reliable — they just move the pain somewhere quieter. I've chased stuck workers enough times to respect backpressure. It's super tempting to add retries everywhere, right?

But I won't touch retry logic without a dead-letter bucket — otherwise poison pills loop forever. Here's the thing: you can't debug what silently drops on the floor. Turns out, one counter per failure mode saves hours of guessing.

Keep the consumer simple. Measure lag directly, and alert before the backlog gets wild!
""",
}

VOICE_B_SAMPLES = {
    "essay-1.md": """# Architectural boundaries in distributed storage

When an engineering organization partitions a transactional storage engine across independent availability zones, the coordination protocol must account for asymmetric network delays rather than assuming uniform round-trip latency; otherwise, leader election timers expire prematurely during benign congestion episodes. You should evaluate each failure detector against measured tail distributions from production traffic before tightening lease durations.

Furthermore, operators cannot rely solely on synthetic failover drills conducted against idle clusters; real workloads introduce write amplification, compaction stalls, and garbage collection pauses that alter recovery timelines substantially. If you document every assumption underlying the quorum calculation, downstream maintainers will understand why a specific timeout threshold exists and when it is safe to revise.
""",
    "essay-2.md": """# Schema evolution without downtime

Relational migrations that rewrite wide tables under an exclusive lock inevitably stall concurrent application requests; therefore, teams operating continuous deployment pipelines separate structural additions from destructive cleanups across distinct release phases. You can introduce a nullable column, backfill historical records in bounded batches, and verify query plans before enforcing non-null constraints on the primary table.

Although multi-phase rollouts require additional coordination between database administrators and service owners, they preserve backward compatibility throughout rolling restarts; consequently, an unexpected regression in application code does not force a risky point-in-time database restoration. You will obtain faster recoveries when every migration step remains independently reversible under ordinary production load.
""",
    "essay-3.md": """# Observability for asynchronous pipelines

Instrumentation across message-driven architectures frequently fails because engineers record queue insertion timestamps without propagating trace context into downstream worker processes; as a result, dashboards display healthy ingestion rates while end-to-end fulfillment latency degrades silently. You should emit structured correlation identifiers at every stage boundary so that operators can reconstruct the exact causal path of a delayed job.

In addition, alert definitions should measure sustained consumer lag relative to business service-level objectives rather than triggering on brief transient spikes; excessive false positives erode on-call confidence and obscure genuine saturation events. When you align metric cardinality with diagnostic questions, incident responders isolate root causes rapidly without scanning gigabytes of unstructured logs.
""",
}


class StylometryCLI(unittest.TestCase):
    def test_preprocessing_strips_code_quotes_frontmatter_and_counts_structure(self):
        doc = """---
author: Alice
---

# Heading one

Dr. Smith tested v1.2 (e.g. `run_fast(a; b)` at https://example.com/path) and saw 3.14 seconds.

> "Quoted words with em dashes — and semicolons; must not count."

```js
const x = 1; // semicolon and delve crucial must not count
```

Check [the docs](https://example.com) for details:
- First bullet item here.
- Second bullet item here.
"""
        proc = run_cli("measure", "-", "--format", "json", "--min-words", "10", stdin=doc)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)

        # Quoted em dash/semicolon and code semicolons must not leak into prose punctuation.
        self.assertEqual(data["punctuation_per_1k"]["em_dash"], 0.0)
        self.assertEqual(data["punctuation_per_1k"]["semicolon"], 0.0)
        # List-introducing colon before bullet items must not be counted as a mid-sentence colon.
        self.assertEqual(data["punctuation_per_1k"]["mid_sentence_colon"], 0.0)
        # Abbreviations (Dr., e.g.) and decimals (v1.2, 3.14) must not shatter the first sentence.
        # 4 sentences: Dr. Smith..., Check the docs..., First bullet..., Second bullet...
        self.assertEqual(data["corpus"]["total_sentences"], 4)
        # Structural counts captured before stripping.
        self.assertGreater(data["structure_per_1k"]["headings"], 0)
        self.assertGreater(data["structure_per_1k"]["code_blocks"], 0)
        self.assertGreater(data["structure_per_1k"]["inline_code"], 0)
        self.assertGreater(data["structure_per_1k"]["links"], 0)
        self.assertGreater(data["structure_per_1k"]["blockquotes"], 0)
        self.assertGreater(data["structure_per_1k"]["bullet_items"], 0)

    def test_contraction_rate_ignores_possessives(self):
        doc = (
            "Alice's dog and Python's runtime and Bob's laptop do not fail here. "
            "It is clear that we are ready and they will not stop. "
            "We cannot ignore that there is a real limit and it is obvious."
        )
        proc = run_cli("measure", "-", "--format", "json", "--min-words", "10", stdin=doc)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["voice_and_stance"]["contraction_rate"], 0.0)
        self.assertEqual(data["voice_and_stance"]["contractions_per_1k"], 0.0)

        contracted = (
            "It's clear we're ready and they won't stop. "
            "I don't think there's a catch, and we've checked that you'll see it's fast."
        )
        proc2 = run_cli("measure", "-", "--format", "json", "--min-words", "10", stdin=contracted)
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        data2 = json.loads(proc2.stdout)
        self.assertEqual(data2["voice_and_stance"]["contraction_rate"], 1.0)

    def test_distinguishes_contrasting_voices_and_technical_writing_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            dir_a = os.path.join(tmp, "voice_a")
            dir_b = os.path.join(tmp, "voice_b")
            os.makedirs(dir_a)
            os.makedirs(dir_b)
            for name, body in VOICE_A_SAMPLES.items():
                with open(os.path.join(dir_a, name), "w", encoding="utf-8") as f:
                    f.write(body)
            for name, body in VOICE_B_SAMPLES.items():
                with open(os.path.join(dir_b, name), "w", encoding="utf-8") as f:
                    f.write(body)

            profile_a_path = os.path.join(tmp, "profile_a.json")
            proc_a = run_cli("measure", dir_a, "--out", profile_a_path, "--format", "json")
            self.assertEqual(proc_a.returncode, 0, proc_a.stderr)
            prof_a = json.loads(proc_a.stdout)

            proc_b = run_cli("measure", dir_b, "--format", "json")
            self.assertEqual(proc_b.returncode, 0, proc_b.stderr)
            prof_b = json.loads(proc_b.stdout)

            # Voice A is shorter, heavily contracted, uses em dashes, first-person, and conversational markers.
            self.assertLess(prof_a["rhythm"]["sentence_words"]["median"], prof_b["rhythm"]["sentence_words"]["median"])
            self.assertGreater(prof_a["voice_and_stance"]["contraction_rate"], 0.7)
            self.assertLess(prof_b["voice_and_stance"]["contraction_rate"], 0.1)

            overrides_a = {item["rule"] for item in prof_a["technical_writing_tensions"]["overrides"]}
            overrides_b = {item["rule"] for item in prof_b["technical_writing_tensions"]["overrides"]}

            self.assertIn("em_dash", overrides_a)
            self.assertIn("first_person_perspective", overrides_a)
            self.assertIn("conversational_markers", overrides_a)
            self.assertNotIn("semicolon", overrides_a)

            self.assertIn("semicolon", overrides_b)
            self.assertIn("long_sentences", overrides_b)
            self.assertNotIn("em_dash", overrides_b)
            self.assertNotIn("conversational_markers", overrides_b)

            # Safe relative sample names only (no absolute paths leaked into profile.json).
            with open(profile_a_path, encoding="utf-8") as f:
                saved_text = f.read()
            self.assertNotIn(tmp, saved_text)
            self.assertEqual(sorted(s["name"] for s in prof_a["samples"]), ["post-1.md", "post-2.md", "post-3.md"])

            # Cross-sample recurring phrase surfaced from Voice A ("here's the thing" / "turns out").
            phrases_a = {item["phrase"] for item in prof_a["lexicon"]["recurring_phrases"]}
            self.assertIn("turns out", phrases_a)

    def test_compare_passes_matching_draft_and_flags_drift_and_ai_tells(self):
        with tempfile.TemporaryDirectory() as tmp:
            dir_a = os.path.join(tmp, "voice_a")
            os.makedirs(dir_a)
            for name, body in VOICE_A_SAMPLES.items():
                with open(os.path.join(dir_a, name), "w", encoding="utf-8") as f:
                    f.write(body)

            profile_path = os.path.join(tmp, "profile.json")
            proc = run_cli("measure", dir_a, "--out", profile_path, "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stderr)

            matching_draft = """Look, I've debugged enough flaky tests — and it's rarely the test runner. Honestly, we're usually dealing with shared clocks or hidden timers. Here's the thing: once a test sleeps for 500ms, CI turns into a casino!

I don't buy "just add retries" — that hides the real race. Turns out, passing a fake clock fixes the weird failures fast. Keep the harness boring, and you'll trust red builds again!
"""
            cmp_match = run_cli("compare", "--profile", profile_path, "-", "--format", "json", stdin=matching_draft)
            self.assertEqual(cmp_match.returncode, 0, cmp_match.stderr)
            res_match = json.loads(cmp_match.stdout)
            self.assertEqual(res_match["ai_tells"], [])

            mismatched_with_slop = (
                VOICE_B_SAMPLES["essay-1.md"]
                + "\nAdditionally, it is crucial to delve into the vibrant landscape and leverage this paradigm.\n"
            )
            cmp_bad = run_cli("compare", "--profile", profile_path, "-", "--format", "json", stdin=mismatched_with_slop)
            self.assertEqual(cmp_bad.returncode, 0, cmp_bad.stderr)
            res_bad = json.loads(cmp_bad.stdout)

            self.assertGreater(res_bad["out_of_band_count"], res_match["out_of_band_count"])
            by_metric = {row["metric"]: row["status"] for row in res_bad["metrics"]}
            self.assertEqual(by_metric["sentence_median"], "high")
            self.assertEqual(by_metric["contraction_rate"], "low")
            self.assertEqual(by_metric["em_dash"], "low")

            tell_terms = {t["term"] for t in res_bad["ai_tells"]}
            self.assertTrue({"additionally", "crucial", "delve", "vibrant", "landscape", "leverage"} <= tell_terms)

    def test_mixed_register_and_thin_corpus_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Tiny corpus triggers insufficient warning.
            tiny = os.path.join(tmp, "tiny.txt")
            with open(tiny, "w", encoding="utf-8") as f:
                f.write("Short sample with twenty five words so it passes the per sample minimum but stays far below the corpus floor for reliable stylometry metrics.")
            proc_tiny = run_cli("measure", tiny, "--format", "json")
            self.assertEqual(proc_tiny.returncode, 0, proc_tiny.stderr)
            tiny_data = json.loads(proc_tiny.stdout)
            self.assertEqual(tiny_data["corpus"]["sufficiency"], "insufficient")
            self.assertTrue(tiny_data["corpus"]["warnings"])

            # Mixing very terse notes with long academic essays sets register_mixed.
            mixed_dir = os.path.join(tmp, "mixed")
            os.makedirs(mixed_dir)
            with open(os.path.join(mixed_dir, "a.md"), "w", encoding="utf-8") as f:
                f.write("Ship it. Cut scope. Fix tests. Run ci. Merge fast. Check logs. Stay sharp. Ship again. Watch metrics. Keep moving. Stay calm. Build clean. Ship small. Test early. Keep going.")
            with open(os.path.join(mixed_dir, "b.md"), "w", encoding="utf-8") as f:
                f.write(VOICE_B_SAMPLES["essay-1.md"])
            with open(os.path.join(mixed_dir, "c.md"), "w", encoding="utf-8") as f:
                f.write(VOICE_B_SAMPLES["essay-2.md"])

            proc_mixed = run_cli("measure", mixed_dir, "--format", "json")
            self.assertEqual(proc_mixed.returncode, 0, proc_mixed.stderr)
            mixed_data = json.loads(proc_mixed.stdout)
            self.assertTrue(mixed_data["corpus"]["register_mixed"])

    def test_html_extraction_and_markdown_output(self):
        html_doc = """<html><head><style>body { color: red; }</style><script>var x = "delve";</script></head>
<body><h1>Title ignored</h1><p>I&apos;ve written clean prose &amp; clear examples. We don&apos;t hide state behind magic layers.</p>
<pre>const bad = 1; // ignored;</pre><blockquote>Quoted text — ignored.</blockquote>
<p>Keep functions small. Test behavior directly. Read the output before shipping anything to users.</p></body></html>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "page.html")
            with open(path, "w", encoding="utf-8") as f:
                f.write(html_doc)
            proc = run_cli("measure", path, "--format", "markdown")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("# Stylometry profile", proc.stdout)
            self.assertIn("## Technical-writing boundary", proc.stdout)
            self.assertIn("em dashes 0.0", proc.stdout)


if __name__ == "__main__":
    unittest.main()
