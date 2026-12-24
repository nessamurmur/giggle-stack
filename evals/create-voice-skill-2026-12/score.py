#!/usr/bin/env python3
"""Independent offline authorship and boundary scorer for create-voice-skill evals.

Uses Burrows' Delta (z-scored function words) and character 4-gram cosine similarity,
which stylometry.py does not optimize, plus a train-set memorization guard and a
generated-skill boundary audit. Zero external dependencies (Python 3 stdlib only).
"""
import argparse
import json
import math
import os
import re
import sys
from collections import Counter

SUPPORTED_EXTS = {".md", ".markdown", ".mdx", ".txt", ".rst"}

# Topic-independent English function words and contractions for Cosine Delta.
DELTA_FUNCTION_WORDS = [
    "the", "of", "and", "to", "a", "in", "that", "is", "it", "for",
    "on", "with", "as", "are", "was", "be", "this", "by", "from", "or",
    "at", "not", "but", "have", "an", "they", "which", "one", "you", "all",
    "we", "can", "if", "when", "so", "what", "there", "more", "about", "up",
    "out", "into", "than", "then", "now", "only", "also", "just", "like", "how",
    "because", "while", "where", "even", "still", "though", "yet", "however",
    "instead", "already", "often", "never", "always", "here", "too", "very",
    "i", "me", "my", "our", "your", "their", "them", "us", "its", "he", "she",
    "his", "her", "who", "will", "would", "could", "should", "may", "might",
    "must", "do", "does", "did", "been", "being", "has", "had", "were", "no",
    "yes", "any", "some", "each", "every", "most", "much", "many", "few", "own",
    "same", "such", "other", "another", "between", "through", "over", "under",
    "before", "after", "without", "within", "during", "rather",
    "i'm", "i've", "i'd", "i'll", "it's", "that's", "there's", "here's",
    "we're", "we've", "we'd", "you're", "you've", "you'll", "they're",
    "don't", "doesn't", "didn't", "can't", "won't", "isn't", "aren't",
    "wasn't", "weren't", "haven't", "hasn't", "wouldn't", "couldn't", "shouldn't",
]

UNSLOP_TELLS = [
    "additionally", "crucial", "delve", "enhance", "foster", "landscape",
    "pivotal", "showcase", "testament", "underscore", "vibrant",
    "substrate", "wedge", "vector", "nexus", "primitive", "paradigm",
    "ratchet", "north star", "flywheel", "utilize", "leverage",
    "serves as", "stands as", "boasts", "it is important to note",
]

TECHNICAL_WRITING_COPIED_PHRASES = [
    "write so a tired engineer understands",
    "cut every word that does no work",
    "one document, one mode",
    "put the warning or condition before the step",
    "leave no sentence open to two readings",
    "make statements load one at a time",
    "split instructions longer than about 20 words",
    "give each word one meaning",
    "keep words like \"only\" and \"not\" next to",
]

PRIVATE_PATH_RE = re.compile(r"(?<![\w~.-])(?:/home/[a-z_][\w-]*|/Users/[A-Za-z][\w-]*)/")
WORD_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")


def clean_prose(raw_text):
    text = (
        raw_text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\r\n", "\n")
    )
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            text = text[end + 5 :]
    text = re.sub(r"(?m)^[ \t]*(```|~~~).*?\n.*?^[ \t]*\1[ \t]*$", "\n", text, flags=re.S)
    text = re.sub(r"(?m)^[ \t]*>.*$", "", text)
    text = re.sub(r"(?m)^[ \t]*#{1,6}\s+.+$", "", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`[^`\n]+`", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def word_tokens(prose):
    return WORD_RE.findall(prose.lower())


def function_word_freq(prose):
    toks = word_tokens(prose)
    n = len(toks)
    if n == 0:
        return {w: 0.0 for w in DELTA_FUNCTION_WORDS}
    counts = Counter(toks)
    return {w: counts.get(w, 0) / n for w in DELTA_FUNCTION_WORDS}


def char_ngram_freq(prose, n=4):
    normalized = re.sub(r"\s+", " ", prose.lower()).strip()
    total = len(normalized) - n + 1
    if total <= 0:
        return Counter()
    counts = Counter(normalized[i : i + n] for i in range(total))
    return {gram: c / total for gram, c in counts.items()}


def cosine_similarity(vec_a, vec_b):
    if not vec_a or not vec_b:
        return 0.0
    common = vec_a.keys() & vec_b.keys()
    dot = sum(vec_a[k] * vec_b[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def load_author_corpora(root_dir):
    """Load {<author>: [(filename, prose), ...]} from immediate subdirectories."""
    authors = {}
    for entry in sorted(os.listdir(root_dir)):
        sub = os.path.join(root_dir, entry)
        if entry.startswith(".") or not os.path.isdir(sub):
            continue
        docs = []
        for fn in sorted(os.listdir(sub)):
            if fn.startswith("."):
                continue
            ext = os.path.splitext(fn)[1].lower()
            if ext not in SUPPORTED_EXTS:
                continue
            path = os.path.join(sub, fn)
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                prose = clean_prose(f.read())
            if word_tokens(prose):
                docs.append((fn, prose))
        if docs:
            authors[entry] = docs
    return authors


def build_reference_models(author_docs, max_char_grams=2000, max_function_words=100):
    """Build Cosine Delta stats (document-level SD) and top-K char-4-gram vectors."""
    authors = sorted(author_docs.keys())
    all_doc_fws = []
    author_combined = {}
    corpus_counts = Counter()

    for a in authors:
        texts = [prose for _, prose in author_docs[a]]
        author_combined[a] = "\n\n".join(texts)
        for text in texts:
            all_doc_fws.append(function_word_freq(text))
            corpus_counts.update(word_tokens(text))

    fw_by_author = {a: function_word_freq(author_combined[a]) for a in authors}

    means = {}
    sds = {}
    for w in DELTA_FUNCTION_WORDS:
        vals = [doc_fw[w] for doc_fw in all_doc_fws]
        mean = sum(vals) / len(vals)
        var = sum((v - mean) ** 2 for v in vals) / len(vals)
        means[w] = mean
        sds[w] = math.sqrt(var)

    # Drop hapax function words (count < 2) so single occurrences cannot dominate short drafts.
    candidates = [w for w in DELTA_FUNCTION_WORDS if corpus_counts.get(w, 0) >= 2 and sds[w] > 1e-9]
    candidates.sort(key=lambda w: (-corpus_counts[w], w))
    active_words = candidates[:max_function_words]
    z_by_author = {
        a: {w: (fw_by_author[a][w] - means[w]) / sds[w] for w in active_words}
        for a in authors
    }

    raw_grams = {a: char_ngram_freq(author_combined[a], n=4) for a in authors}
    combined_rank = Counter()
    for vec in raw_grams.values():
        for g, freq in vec.items():
            combined_rank[g] += freq
    vocab = {g for g, _ in combined_rank.most_common(max_char_grams)}
    char_by_author = {
        a: {g: freq for g, freq in vec.items() if g in vocab}
        for a, vec in raw_grams.items()
    }
    return {
        "authors": authors,
        "active_words": active_words,
        "means": means,
        "sds": sds,
        "z_by_author": z_by_author,
        "char_vocab": vocab,
        "char_by_author": char_by_author,
    }


def score_prose_against_models(prose, models):
    fw = function_word_freq(prose)
    active = models["active_words"]
    z_draft = {
        w: (fw[w] - models["means"][w]) / models["sds"][w]
        for w in active
    }
    delta = {}
    for a in models["authors"]:
        if not active:
            delta[a] = 1.0
        else:
            ref = models["z_by_author"][a]
            delta[a] = round(1.0 - cosine_similarity(z_draft, ref), 4)

    raw_c = char_ngram_freq(prose, n=4)
    c_draft = {g: freq for g, freq in raw_c.items() if g in models["char_vocab"]}
    char_cos = {
        a: round(cosine_similarity(c_draft, models["char_by_author"][a]), 4)
        for a in models["authors"]
    }

    delta_pred = min(models["authors"], key=lambda a: (delta[a], a))
    char_pred = max(models["authors"], key=lambda a: (char_cos[a], a))
    return {
        "burrows_delta": delta,
        "burrows_predicted": delta_pred,
        "char4_cosine": char_cos,
        "char4_predicted": char_pred,
    }


def longest_shared_ngram(draft_prose, train_docs, max_n=20):
    draft_toks = word_tokens(draft_prose)
    if not draft_toks:
        return {"length": 0, "phrase": "", "source": ""}

    best = {"length": 0, "phrase": "", "source": ""}
    for fn, train_prose in train_docs:
        train_toks = word_tokens(train_prose)
        if not train_toks:
            continue
        positions = {}
        for idx, tok in enumerate(train_toks):
            positions.setdefault(tok, []).append(idx)
        for i, tok in enumerate(draft_toks):
            for j in positions.get(tok, ()):
                span = 1
                while (
                    span < max_n
                    and i + span < len(draft_toks)
                    and j + span < len(train_toks)
                    and draft_toks[i + span] == train_toks[j + span]
                ):
                    span += 1
                if span > best["length"]:
                    best = {
                        "length": span,
                        "phrase": " ".join(draft_toks[i : i + span]),
                        "source": fn,
                    }
    return best


def find_unslop_tells(prose):
    lower = prose.lower()
    hits = {}
    for term in UNSLOP_TELLS:
        n = len(re.findall(r"\b" + re.escape(term) + r"\b", lower))
        if n > 0:
            hits[term] = n
    return hits


def doc_features(prose):
    toks = word_tokens(prose)
    n_words = len(toks)
    word_counts = Counter(toks)
    fw_counts = {w: word_counts.get(w, 0) for w in DELTA_FUNCTION_WORDS}
    fw_freq = {w: (fw_counts[w] / n_words if n_words else 0.0) for w in DELTA_FUNCTION_WORDS}

    normalized = re.sub(r"\s+", " ", prose.lower()).strip()
    total_chars = max(0, len(normalized) - 3)
    char_counts = Counter(normalized[i : i + 4] for i in range(total_chars))
    return {
        "n_words": n_words,
        "fw_counts": fw_counts,
        "fw_freq": fw_freq,
        "total_chars": total_chars,
        "char_counts": char_counts,
    }


def score_precomputed_loo(held_feat, ref_by_author, max_char_grams=2000, max_function_words=100):
    authors = sorted(ref_by_author.keys())
    all_doc_fws = [f["fw_freq"] for feats in ref_by_author.values() for f in feats]
    corpus_fw = Counter()
    fw_by_author = {}
    char_raw = {}

    for a in authors:
        feats = ref_by_author[a]
        total_w = sum(f["n_words"] for f in feats)
        a_fw = Counter()
        a_char = Counter()
        total_c = sum(f["total_chars"] for f in feats)
        for f in feats:
            for w, c in f["fw_counts"].items():
                if c:
                    a_fw[w] += c
            a_char.update(f["char_counts"])
        corpus_fw.update(a_fw)
        fw_by_author[a] = {w: (a_fw[w] / total_w if total_w else 0.0) for w in DELTA_FUNCTION_WORDS}
        char_raw[a] = {g: c / total_c for g, c in a_char.items()} if total_c else {}

    means = {}
    sds = {}
    for w in DELTA_FUNCTION_WORDS:
        vals = [doc_fw[w] for doc_fw in all_doc_fws]
        mean = sum(vals) / len(vals)
        var = sum((v - mean) ** 2 for v in vals) / len(vals)
        means[w] = mean
        sds[w] = math.sqrt(var)

    candidates = [w for w in DELTA_FUNCTION_WORDS if corpus_fw.get(w, 0) >= 2 and sds[w] > 1e-9]
    candidates.sort(key=lambda w: (-corpus_fw[w], w))
    active = candidates[:max_function_words]
    z_by_author = {a: {w: (fw_by_author[a][w] - means[w]) / sds[w] for w in active} for a in authors}
    z_draft = {w: (held_feat["fw_freq"][w] - means[w]) / sds[w] for w in active}

    delta = {
        a: (round(1.0 - cosine_similarity(z_draft, z_by_author[a]), 4) if active else 1.0)
        for a in authors
    }

    combined_rank = Counter()
    for vec in char_raw.values():
        for g, freq in vec.items():
            combined_rank[g] += freq
    vocab = {g for g, _ in combined_rank.most_common(max_char_grams)}
    total_hc = held_feat["total_chars"]
    c_draft = (
        {g: held_feat["char_counts"][g] / total_hc for g in vocab if g in held_feat["char_counts"]}
        if total_hc else {}
    )
    char_cos = {
        a: round(cosine_similarity(c_draft, {g: freq for g, freq in char_raw[a].items() if g in vocab}), 4)
        for a in authors
    }

    return {
        "burrows_predicted": min(authors, key=lambda a: (delta[a], a)),
        "char4_predicted": max(authors, key=lambda a: (char_cos[a], a)),
    }


def cmd_sensitivity(args):
    corpora = load_author_corpora(args.corpus_root)
    if len(corpora) < 2:
        print("Need at least 2 author subdirectories to run sensitivity.", file=sys.stderr)
        return 1
    for author, docs in corpora.items():
        if len(docs) < 2:
            print(f"Author '{author}' needs at least 2 documents for leave-one-out sensitivity.", file=sys.stderr)
            return 1

    feats_by_author = {
        author: [(fn, doc_features(prose)) for fn, prose in docs]
        for author, docs in corpora.items()
    }

    cases = []
    delta_hits = 0
    char_hits = 0
    for author, items in feats_by_author.items():
        for idx, (fn, held_feat) in enumerate(items):
            ref_by_author = {}
            for other, other_items in feats_by_author.items():
                if other == author:
                    ref_by_author[other] = [f for i, (_, f) in enumerate(other_items) if i != idx]
                else:
                    ref_by_author[other] = [f for _, f in other_items]
            res = score_precomputed_loo(held_feat, ref_by_author)
            delta_ok = res["burrows_predicted"] == author
            char_ok = res["char4_predicted"] == author
            delta_hits += int(delta_ok)
            char_hits += int(char_ok)
            cases.append({
                "author": author,
                "doc": fn,
                "burrows_predicted": res["burrows_predicted"],
                "burrows_ok": delta_ok,
                "char4_predicted": res["char4_predicted"],
                "char4_ok": char_ok,
            })

    total = len(cases)
    delta_acc = round(delta_hits / total, 4)
    char_acc = round(char_hits / total, 4)
    passed = delta_acc >= args.min_accuracy and char_acc >= args.min_accuracy
    report = {
        "authors": sorted(corpora.keys()),
        "total_docs": total,
        "burrows_accuracy": delta_acc,
        "char4_accuracy": char_acc,
        "min_accuracy": args.min_accuracy,
        "passed": passed,
        "cases": cases,
    }

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print("# Attribution sensitivity gate\n")
        print(f"- Authors: {', '.join(report['authors'])} ({total} documents, leave-one-out).")
        print(f"- Burrows' Delta accuracy: {delta_acc:.1%} ({delta_hits}/{total}).")
        print(f"- Char 4-gram cosine accuracy: {char_acc:.1%} ({char_hits}/{total}).")
        print(f"- Gate (>= {args.min_accuracy:.0%} on both): {'PASS' if passed else 'FAIL'}.")
    return 0 if passed else 1


def cmd_score(args):
    heldout = load_author_corpora(args.heldout)
    if args.target not in heldout:
        print(f"Target author '{args.target}' not found in {args.heldout}.", file=sys.stderr)
        return 1
    if len(heldout) < 2:
        print("Heldout directory needs at least 2 author subdirectories.", file=sys.stderr)
        return 1

    models = build_reference_models(heldout)

    if args.draft == "-":
        draft_name = "stdin"
        raw_draft = sys.stdin.read()
    else:
        draft_name = os.path.basename(args.draft)
        with open(args.draft, encoding="utf-8", errors="replace") as f:
            raw_draft = f.read()

    prose = clean_prose(raw_draft)
    res = score_prose_against_models(prose, models)
    others = [a for a in models["authors"] if a != args.target]

    target_delta = res["burrows_delta"][args.target]
    best_other_delta = min(res["burrows_delta"][a] for a in others)
    delta_margin = round(best_other_delta - target_delta, 4)

    target_char = res["char4_cosine"][args.target]
    best_other_char = max(res["char4_cosine"][a] for a in others)
    char_margin = round(target_char - best_other_char, 4)

    memorization = None
    if args.train:
        train_corpora = load_author_corpora(args.train)
        memorization = longest_shared_ngram(prose, train_corpora.get(args.target, []))

    report = {
        "draft": draft_name,
        "target": args.target,
        "word_count": len(word_tokens(prose)),
        "burrows_delta": res["burrows_delta"],
        "burrows_predicted": res["burrows_predicted"],
        "burrows_hit": res["burrows_predicted"] == args.target,
        "burrows_margin": delta_margin,
        "char4_cosine": res["char4_cosine"],
        "char4_predicted": res["char4_predicted"],
        "char4_hit": res["char4_predicted"] == args.target,
        "char4_margin": char_margin,
        "memorization": memorization,
        "unslop_tells": find_unslop_tells(prose),
    }

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"# Independent voice score: {draft_name}\n")
        print(f"- Target author: `{args.target}` ({report['word_count']} prose words).")
        print(
            f"- Burrows' Delta: target {target_delta}, nearest distractor {best_other_delta}, "
            f"margin {delta_margin:+.4f} (predicted `{report['burrows_predicted']}`)."
        )
        print(
            f"- Char 4-gram cosine: target {target_char}, nearest distractor {best_other_char}, "
            f"margin {char_margin:+.4f} (predicted `{report['char4_predicted']}`)."
        )
        if memorization is not None:
            print(
                f"- Train-set memorization guard: longest shared n-gram {memorization['length']} words"
                + (f' ("{memorization["phrase"]}" in {memorization["source"]}).' if memorization["phrase"] else ".")
            )
        tells = report["unslop_tells"]
        print(f"- Unslop tells: {', '.join(f'{k} ({v}x)' for k, v in tells.items()) if tells else 'none'}.")
    return 0


def cmd_audit_skill(args):
    with open(args.skill_md, encoding="utf-8") as f:
        text = f.read()

    lines = text.splitlines()
    problems = []

    fm_match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not fm_match:
        problems.append("missing YAML frontmatter")
    else:
        fm_body = fm_match.group(1)
        if not re.search(r"(?m)^name:\s*\S+", fm_body):
            problems.append("frontmatter missing name")
        if not re.search(r"(?m)^description:\s*\S+", fm_body):
            problems.append("frontmatter missing description")

    if len(lines) > args.max_lines:
        problems.append(f"skill exceeds {args.max_lines} lines ({len(lines)} lines)")

    lower = text.lower()
    if "technical-writing" not in lower:
        problems.append("missing delegation to technical-writing")
    if "unslop" not in lower:
        problems.append("missing delegation to unslop")

    copied = [p for p in TECHNICAL_WRITING_COPIED_PHRASES if p in lower]
    if copied:
        problems.append(f"copies technical-writing boilerplate: {', '.join(copied)}")

    if PRIVATE_PATH_RE.search(text):
        problems.append("contains a local home path")

    report = {
        "file": os.path.basename(args.skill_md),
        "line_count": len(lines),
        "max_lines": args.max_lines,
        "passed": len(problems) == 0,
        "problems": problems,
    }
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"# Voice skill boundary audit: {report['file']}\n")
        print(f"- Lines: {report['line_count']}/{report['max_lines']}.")
        print(f"- Result: {'PASS' if report['passed'] else 'FAIL'}.")
        for p in problems:
            print(f"- Problem: {p}.")
    return 0 if report["passed"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline independent scorer for create-voice-skill evals.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_sens = sub.add_parser("sensitivity", help="Run leave-one-out attribution gate on real author corpora.")
    p_sens.add_argument("corpus_root", help="Directory with one subfolder per author.")
    p_sens.add_argument("--min-accuracy", type=float, default=0.90)
    p_sens.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p_sens.set_defaults(func=cmd_sensitivity)

    p_score = sub.add_parser("score", help="Score a candidate draft against held-out author corpora.")
    p_score.add_argument("--heldout", required=True, help="Directory with one held-out subfolder per author.")
    p_score.add_argument("--train", help="Optional train-split directory for memorization n-gram checks.")
    p_score.add_argument("--target", required=True, help="Target author folder name.")
    p_score.add_argument("draft", help="Draft file path or '-' for stdin.")
    p_score.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p_score.set_defaults(func=cmd_score)

    p_audit = sub.add_parser("audit-skill", help="Audit a generated voice SKILL.md for boundary compliance.")
    p_audit.add_argument("skill_md", help="Path to generated SKILL.md.")
    p_audit.add_argument("--max-lines", type=int, default=120)
    p_audit.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p_audit.set_defaults(func=cmd_audit_skill)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
