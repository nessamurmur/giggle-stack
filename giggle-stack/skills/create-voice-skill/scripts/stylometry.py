#!/usr/bin/env python3
"""Measure stylometric features of a writing corpus and compare drafts against a profile.

Zero external dependencies (Python 3 standard library only).
"""
import argparse
import html
import json
import math
import os
import re
import sys
from collections import Counter

SUPPORTED_EXTS = {".md", ".markdown", ".mdx", ".txt", ".rst", ".html", ".htm"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}

CODE_SENTINEL = "INLINECODE"

ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "vs", "etc",
    "fig", "no", "vol", "al", "inc", "ltd", "corp", "dept", "est",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept",
    "oct", "nov", "dec", "approx", "ref",
}

APOSTROPHE_S_CONTRACTIONS = {
    "it's", "that's", "there's", "here's", "what's", "who's", "where's",
    "when's", "how's", "he's", "she's", "let's", "everything's",
    "nothing's", "something's", "everyone's", "someone's", "why's",
}

UNCONTRACTED_RE = re.compile(
    r"\b("
    r"do not|does not|did not|is not|are not|was not|were not|"
    r"have not|has not|had not|will not|would not|could not|should not|"
    r"cannot|can not|must not|"
    r"it is|that is|there is|here is|what is|who is|he is|she is|"
    r"i am|we are|they are|you are|"
    r"i have|we have|they have|you have|"
    r"i will|we will|they will|you will|"
    r"i would|we would|they would|you would|"
    r"let us"
    r")\b",
    re.IGNORECASE,
)

FIRST_SINGULAR = {"i", "me", "my", "mine", "myself", "i'm", "i've", "i'd", "i'll"}
FIRST_PLURAL = {"we", "us", "our", "ours", "ourselves", "we're", "we've", "we'd", "we'll"}
SECOND_PERSON = {
    "you", "your", "yours", "yourself", "yourselves",
    "you're", "you've", "you'd", "you'll",
}
INITIAL_CONJUNCTIONS = {"and", "but", "so", "or", "yet"}

FUNCTION_WORDS = {
    "the", "of", "and", "to", "a", "in", "that", "is", "it", "for",
    "on", "with", "as", "are", "was", "be", "this", "by", "from", "or",
    "at", "not", "but", "have", "an", "they", "which", "one", "you", "all",
    "we", "can", "if", "when", "so", "what", "there", "more", "about", "up",
    "out", "into", "than", "then", "now", "only", "also", "just", "like", "how",
    "because", "while", "where", "even", "still", "though", "yet", "however",
    "instead", "already", "often", "never", "always", "here", "too", "very",
}

PURE_GLUE = {
    "the", "a", "an", "of", "to", "in", "for", "on", "at", "by", "with",
    "from", "is", "are", "was", "were", "be", "been", "being", "and", "or",
    "that", "this", "these", "those", "it", "its", "as", "if", "has", "have",
    "had", "will", "would", "can", "could", "we", "you", "they", "he", "she",
    "i", "my", "our", "your", "their", "not", "do", "does", "did",
}

DISCOURSE_MARKERS = {
    "hedges": [
        "maybe", "probably", "perhaps", "might", "seems", "seem", "roughly",
        "mostly", "arguably", "likely", "sometimes", "somewhat", "fairly",
        "kind of", "sort of", "tend to", "a bit", "in general",
    ],
    "boosters": [
        "actually", "clearly", "obviously", "always", "never", "definitely",
        "literally", "completely", "entirely", "absolutely", "certainly",
        "exactly", "simply", "truly",
    ],
    "contrast": [
        "but", "however", "yet", "though", "although", "instead", "still",
        "anyway", "meanwhile", "whereas", "otherwise", "rather",
    ],
    "conversational": [
        "honestly", "folks", "stuff", "pretty", "super", "basically", "okay",
        "ok", "right", "nope", "yep", "yeah", "hey", "cool", "weird", "wild",
        "here's the thing", "turns out", "of course", "by the way",
    ],
}

# Pstack unslop rules 7 and 26 vocabulary/metaphor tells.
UNSLOP_TELLS = [
    "additionally", "crucial", "delve", "enhance", "foster", "landscape",
    "pivotal", "showcase", "testament", "underscore", "vibrant",
    "substrate", "wedge", "vector", "nexus", "primitive", "paradigm",
    "ratchet", "north star", "flywheel", "utilize", "leverage",
    "serves as", "stands as", "boasts", "it is important to note",
]


def percentile(values, p):
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    pos = (len(ordered) - 1) * p
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(ordered[lo])
    frac = pos - lo
    return ordered[lo] * (1.0 - frac) + ordered[hi] * frac


def summary_stats(values):
    if not values:
        return {
            "mean": 0.0, "sd": 0.0, "min": 0.0, "p10": 0.0,
            "p25": 0.0, "median": 0.0, "p75": 0.0, "p90": 0.0, "max": 0.0,
        }
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return {
        "mean": round(mean, 2),
        "sd": round(math.sqrt(variance), 2),
        "min": round(float(min(values)), 2),
        "p10": round(percentile(values, 0.10), 2),
        "p25": round(percentile(values, 0.25), 2),
        "median": round(percentile(values, 0.50), 2),
        "p75": round(percentile(values, 0.75), 2),
        "p90": round(percentile(values, 0.90), 2),
        "max": round(float(max(values)), 2),
    }


def compact_spread(values):
    if not values:
        return {"mean": 0.0, "p25": 0.0, "median": 0.0, "p75": 0.0}
    return {
        "mean": round(sum(values) / len(values), 2),
        "p25": round(percentile(values, 0.25), 2),
        "median": round(percentile(values, 0.50), 2),
        "p75": round(percentile(values, 0.75), 2),
    }


def normalize_quotes(text):
    return (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )


def strip_frontmatter(text):
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def extract_prose(raw_text, is_html=False):
    """Return (cleaned_prose, structure_counts)."""
    text = normalize_quotes(raw_text)
    counts = Counter()

    if is_html:
        counts["headings"] = len(re.findall(r"<h[1-6]\b", text, re.I))
        counts["bullet_items"] = len(re.findall(r"<li\b", text, re.I))
        counts["numbered_items"] = 0
        counts["code_blocks"] = len(re.findall(r"<pre\b", text, re.I))
        counts["inline_code"] = len(re.findall(r"<code\b", text, re.I))
        counts["links"] = len(re.findall(r"<a\s[^>]*href=", text, re.I))
        counts["blockquotes"] = len(re.findall(r"<blockquote\b", text, re.I))
        counts["bold"] = len(re.findall(r"<(?:strong|b)\b", text, re.I))
        counts["italic"] = len(re.findall(r"<(?:em|i)\b", text, re.I))

        text = re.sub(
            r"<(script|style|pre|blockquote|nav|header|footer)\b[^>]*>.*?</\1>",
            "\n\n",
            text,
            flags=re.I | re.S,
        )
        text = re.sub(r"<h[1-6]\b[^>]*>.*?</h[1-6]>", "\n\n", text, flags=re.I | re.S)
        text = re.sub(r"<code\b[^>]*>.*?</code>", f" {CODE_SENTINEL} ", text, flags=re.I | re.S)
        text = re.sub(r"</?(?:p|div|section|article|li|br|tr)\b[^>]*>", "\n\n", text, flags=re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
    else:
        text = strip_frontmatter(text)
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)

        fence_re = re.compile(r"(?m)^[ \t]*(```|~~~).*?\n.*?^[ \t]*\1[ \t]*$", re.S)
        counts["code_blocks"] = len(fence_re.findall(text))
        text = fence_re.sub("\n\n", text)

        counts["blockquotes"] = len(re.findall(r"(?m)^[ \t]*>.*$", text))
        text = re.sub(r"(?m)^[ \t]*>.*$", "", text)

        counts["headings"] = len(re.findall(r"(?m)^[ \t]*#{1,6}\s+.+$", text))
        text = re.sub(r"(?m)^[ \t]*#{1,6}\s+.+$", "", text)

        text = re.sub(r"(?m)^[ \t]*([-*_])(?:\s*\1){2,}[ \t]*$", "", text)
        text = re.sub(r"(?m)^[ \t]*\|.*\|[ \t]*$", "", text)
        text = re.sub(r"(?m)^[ \t]*\[[^\]]+\]:\s+\S+.*$", "", text)

        counts["bullet_items"] = len(re.findall(r"(?m)^[ \t]*[-*+]\s+", text))
        counts["numbered_items"] = len(re.findall(r"(?m)^[ \t]*\d+[.)]\s+", text))

        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
        counts["links"] = len(re.findall(r"\[[^\]]+\]\([^)]+\)", text))
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)

        inline_code_re = re.compile(r"`[^`\n]+`")
        counts["inline_code"] = len(inline_code_re.findall(text))
        text = inline_code_re.sub(CODE_SENTINEL, text)

        counts["bold"] = len(re.findall(r"\*\*[^*\n]+\*\*|__[^_\n]+__", text))
        text = re.sub(r"\*\*([^*\n]+)\*\*|__([^_\n]+)__", lambda m: m.group(1) or m.group(2), text)
        counts["italic"] = len(re.findall(r"(?<!\*)\*[^*\n]+\*(?!\*)", text))
        text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", text)
        text = re.sub(r"~~([^~\n]+)~~", r"\1", text)

        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"https?://\S+", "", text)
        # Keep list items separate from preceding lead-in lines so list colons stay line-final.
        text = re.sub(r"(?m)^[ \t]*(?:[-*+]|\d+[.)])\s+", "\n\n", text)

    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        cleaned = re.sub(r"\s+", " ", block).strip()
        if cleaned:
            paragraphs.append(cleaned)
    return "\n\n".join(paragraphs), dict(counts)


def split_sentences(paragraph):
    """Split a paragraph into sentences while protecting abbreviations and decimals."""
    protected = paragraph
    protected = re.sub(r"\.\.\.", "<ELLIPSIS>", protected)
    protected = re.sub(r"\u2026", "<ELLIPSIS>", protected)
    # Dotted multi-part abbreviations like e.g., i.e., or U.S. must be protected before internal dots.
    protected = re.sub(
        r"\b(?:[A-Za-z]\.){2,}",
        lambda m: m.group(0).replace(".", "<DOT>"),
        protected,
    )
    protected = re.sub(r"(?<=\d)\.(?=\d)", "<DOT>", protected)
    protected = re.sub(r"(?<=[A-Za-z0-9])\.(?=[A-Za-z0-9])", "<DOT>", protected)
    protected = re.sub(r"(?<=\b[A-Z])\.(?=\s+[A-Z]\b)", "<DOT>", protected)
    abbrev_pattern = r"\b(" + "|".join(sorted(ABBREVIATIONS, key=len, reverse=True)) + r")\.(?=\s)"
    protected = re.sub(abbrev_pattern, r"\1<DOT>", protected, flags=re.I)

    parts = re.split(r'(?<=[.!?])(?:["\')\]])*\s+', protected)
    sentences = []
    for part in parts:
        restored = part.replace("<DOT>", ".").replace("<ELLIPSIS>", "...").strip()
        if restored:
            sentences.append(restored)
    return sentences


WORD_RE = re.compile(r"[A-Za-z]+(?:(?:'|(?<!-)-(?!-))[A-Za-z]+)*")


def tokenize_all(text):
    """Return list of raw word tokens including CODE_SENTINEL for sentence-length counts."""
    return WORD_RE.findall(text)


def tokenize_prose_words(text):
    """Return lowercase prose word tokens excluding CODE_SENTINEL."""
    return [tok.lower() for tok in WORD_RE.findall(text) if tok != CODE_SENTINEL]


def is_contraction(word):
    if "'" not in word:
        return False
    if word.endswith("'s"):
        return word in APOSTROPHE_S_CONTRACTIONS
    return bool(re.match(r"^[a-z]+(?:'t|n't|'re|'ve|'ll|'d|'m)$", word))


def compute_mattr(words, window=100):
    if not words:
        return 0.0
    if len(words) <= window:
        return round(len(set(words)) / len(words), 4)
    counts = Counter(words[:window])
    total = len(counts) / window
    steps = len(words) - window
    for i in range(steps):
        out_w = words[i]
        in_w = words[i + window]
        counts[out_w] -= 1
        if counts[out_w] == 0:
            del counts[out_w]
        counts[in_w] += 1
        total += len(counts) / window
    return round(total / (steps + 1), 4)


def compute_yules_k(words):
    n = len(words)
    if n < 2:
        return 0.0
    freqs = Counter(words)
    spectrum = Counter(freqs.values())
    m2 = sum((m * m) * vm for m, vm in spectrum.items())
    return round(10000.0 * (m2 - n) / (n * n), 2)


def count_phrase_occurrences(text_lower, words, phrases):
    hits = Counter()
    word_counts = Counter(words)
    for phrase in phrases:
        if " " in phrase:
            n = len(re.findall(r"\b" + re.escape(phrase) + r"\b", text_lower))
        else:
            n = word_counts.get(phrase, 0)
        if n > 0:
            hits[phrase] = n
    return hits


def analyze_sample(name, raw_text, is_html=False):
    prose, structure_counts = extract_prose(raw_text, is_html=is_html)
    paragraphs = [p for p in prose.split("\n\n") if p.strip()]

    sentences = []
    para_sentence_counts = []
    para_word_counts = []
    for para in paragraphs:
        sents = split_sentences(para)
        valid_sents = [s for s in sents if tokenize_all(s)]
        if not valid_sents:
            continue
        sentences.extend(valid_sents)
        para_sentence_counts.append(len(valid_sents))
        para_word_counts.append(sum(len(tokenize_all(s)) for s in valid_sents))

    prose_words = tokenize_prose_words(prose)
    all_words_count = sum(len(tokenize_all(s)) for s in sentences)
    word_count = len(prose_words)

    sent_lengths = [len(tokenize_all(s)) for s in sentences]
    adjacent_deltas = [
        abs(sent_lengths[i] - sent_lengths[i - 1])
        for i in range(1, len(sent_lengths))
    ]
    short_sents = sum(1 for n in sent_lengths if n <= 8)
    long_sents = sum(1 for n in sent_lengths if n >= 25)
    question_sents = sum(1 for s in sentences if re.search(r'\?["\')\]\s]*$', s))
    exclamation_sents = sum(1 for s in sentences if re.search(r'!["\')\]\s]*$', s))
    single_sent_paras = sum(1 for n in para_sentence_counts if n == 1)

    openers = Counter()
    initial_conj = 0
    for s in sentences:
        toks = tokenize_prose_words(s)
        if toks:
            first = toks[0]
            openers[first] += 1
            if first in INITIAL_CONJUNCTIONS:
                initial_conj += 1

    em_dash = len(re.findall(r"\u2014|(?<!-)\s--\s(?!-)|(?<=\w)--(?=\w)", prose))
    en_dash = len(re.findall(r"\u2013", prose))
    commas = prose.count(",")
    semicolons = prose.count(";")
    colons = prose.count(":")
    mid_sentence_colons = len(re.findall(r":[ \t]+(?=[A-Za-z\"'(\[])", prose))
    parentheticals = re.findall(r"\(([^()]+)\)", prose)
    parenthetical_lengths = [len(tokenize_all(p)) for p in parentheticals if tokenize_all(p)]
    exclamations = prose.count("!")
    questions = prose.count("?")
    ellipses = len(re.findall(r"\.\.\.|\u2026", prose))

    punct_counts = {
        "comma": commas,
        "semicolon": semicolons,
        "colon": colons,
        "mid_sentence_colon": mid_sentence_colons,
        "em_dash": em_dash,
        "en_dash": en_dash,
        "parentheses": len(parenthetical_lengths),
        "exclamation": exclamations,
        "question": questions,
        "ellipsis": ellipses,
    }

    contraction_count = sum(1 for w in prose_words if is_contraction(w))
    prose_lower = prose.lower()
    uncontracted_count = len(UNCONTRACTED_RE.findall(prose_lower))
    contract_denom = contraction_count + uncontracted_count
    contraction_rate = (
        round(contraction_count / contract_denom, 4) if contract_denom >= 2 else None
    )

    first_sg = sum(1 for w in prose_words if w in FIRST_SINGULAR)
    first_pl = sum(1 for w in prose_words if w in FIRST_PLURAL)
    second_p = sum(1 for w in prose_words if w in SECOND_PERSON)

    char_lengths = [len(w.replace("'", "")) for w in prose_words]
    mean_word_chars = round(sum(char_lengths) / word_count, 2) if word_count else 0.0
    short_word_pct = (
        round(100.0 * sum(1 for c in char_lengths if c <= 4) / word_count, 1)
        if word_count else 0.0
    )
    long_word_pct = (
        round(100.0 * sum(1 for c in char_lengths if c >= 7) / word_count, 1)
        if word_count else 0.0
    )

    ngrams = Counter()
    for s in sentences:
        for chunk in s.split(CODE_SENTINEL):
            toks = [w.lower() for w in WORD_RE.findall(chunk)]
            for n in (2, 3):
                for i in range(len(toks) - n + 1):
                    gram = toks[i : i + n]
                    if all(w in PURE_GLUE for w in gram):
                        continue
                    ngrams[" ".join(gram)] += 1

    discourse_hits = {
        cat: count_phrase_occurrences(prose_lower, prose_words, phrases)
        for cat, phrases in DISCOURSE_MARKERS.items()
    }
    unslop_hits = count_phrase_occurrences(prose_lower, prose_words, UNSLOP_TELLS)
    func_counts = Counter(w for w in prose_words if w in FUNCTION_WORDS)

    scale = 1000.0 / word_count if word_count else 0.0
    sent_stats = summary_stats(sent_lengths)
    cv = round(sent_stats["sd"] / sent_stats["mean"], 3) if sent_stats["mean"] > 0 else 0.0

    return {
        "name": name,
        "word_count": word_count,
        "all_words_count": all_words_count,
        "sentence_count": len(sentences),
        "paragraph_count": len(para_sentence_counts),
        "sentence_lengths": sent_lengths,
        "adjacent_deltas": adjacent_deltas,
        "para_sentence_counts": para_sentence_counts,
        "para_word_counts": para_word_counts,
        "parenthetical_lengths": parenthetical_lengths,
        "prose_words": prose_words,
        "openers": openers,
        "initial_conj": initial_conj,
        "short_sents": short_sents,
        "long_sents": long_sents,
        "question_sents": question_sents,
        "exclamation_sents": exclamation_sents,
        "single_sent_paras": single_sent_paras,
        "punct_counts": punct_counts,
        "structure_counts": structure_counts,
        "contraction_count": contraction_count,
        "uncontracted_count": uncontracted_count,
        "first_sg": first_sg,
        "first_pl": first_pl,
        "second_p": second_p,
        "discourse_hits": discourse_hits,
        "unslop_hits": unslop_hits,
        "func_counts": func_counts,
        "ngrams": ngrams,
        "metrics": {
            "sentence_median": sent_stats["median"],
            "sentence_mean": sent_stats["mean"],
            "sentence_cv": cv,
            "short_sentence_pct": round(100.0 * short_sents / len(sentences), 1) if sentences else 0.0,
            "long_sentence_pct": round(100.0 * long_sents / len(sentences), 1) if sentences else 0.0,
            "paragraph_sentences_median": round(percentile(para_sentence_counts, 0.50), 2),
            "single_sentence_paragraph_pct": (
                round(100.0 * single_sent_paras / len(para_sentence_counts), 1)
                if para_sentence_counts else 0.0
            ),
            "contraction_rate": contraction_rate,
            "first_person_singular_per_1k": round(first_sg * scale, 2),
            "first_person_plural_per_1k": round(first_pl * scale, 2),
            "second_person_per_1k": round(second_p * scale, 2),
            "sentence_initial_conjunction_pct": (
                round(100.0 * initial_conj / len(sentences), 1) if sentences else 0.0
            ),
            "question_sentence_pct": round(100.0 * question_sents / len(sentences), 1) if sentences else 0.0,
            "exclamation_sentence_pct": (
                round(100.0 * exclamation_sents / len(sentences), 1) if sentences else 0.0
            ),
            "mean_word_chars": mean_word_chars,
            "short_word_pct": short_word_pct,
            "long_word_pct": long_word_pct,
            "mattr_100": compute_mattr(prose_words, window=100),
            "yules_k": compute_yules_k(prose_words),
            "punctuation_per_1k": {k: round(v * scale, 2) for k, v in punct_counts.items()},
            "discourse_per_1k": {
                cat: round(sum(hits.values()) * scale, 2) for cat, hits in discourse_hits.items()
            },
        },
    }


def detect_technical_writing_tensions(profile, analyzed_samples):
    """Compare corpus measurements against pstack technical-writing and unslop defaults."""
    n = len(analyzed_samples)
    p1k = profile["punctuation_per_1k"]
    rhythm = profile["rhythm"]
    stance = profile["voice_and_stance"]
    discourse = profile["lexicon"]["discourse_per_1k"]

    def share_at_least(fn, threshold):
        if not n:
            return 0.0
        return round(sum(1 for s in analyzed_samples if fn(s) >= threshold) / n, 2)

    checks = [
        {
            "rule": "em_dash",
            "technical_writing_default": "Use periods or commas, not em dashes (technical-writing Global English, unslop rule 13).",
            "measured": p1k["em_dash"],
            "unit": "per 1k words",
            "sample_share": share_at_least(lambda s: s["metrics"]["punctuation_per_1k"]["em_dash"], 2.0),
            "override": p1k["em_dash"] >= 3.0 and share_at_least(
                lambda s: s["metrics"]["punctuation_per_1k"]["em_dash"], 2.0
            ) >= 0.5,
        },
        {
            "rule": "semicolon",
            "technical_writing_default": "Use periods, not semicolons (technical-writing Global English).",
            "measured": p1k["semicolon"],
            "unit": "per 1k words",
            "sample_share": share_at_least(lambda s: s["metrics"]["punctuation_per_1k"]["semicolon"], 1.5),
            "override": p1k["semicolon"] >= 2.0 and share_at_least(
                lambda s: s["metrics"]["punctuation_per_1k"]["semicolon"], 1.5
            ) >= 0.5,
        },
        {
            "rule": "mid_sentence_colon",
            "technical_writing_default": "Colons introduce lists or examples, not mid-sentence connectors (unslop rule 14).",
            "measured": p1k["mid_sentence_colon"],
            "unit": "per 1k words",
            "sample_share": share_at_least(lambda s: s["metrics"]["punctuation_per_1k"]["mid_sentence_colon"], 1.5),
            "override": p1k["mid_sentence_colon"] >= 2.5 and share_at_least(
                lambda s: s["metrics"]["punctuation_per_1k"]["mid_sentence_colon"], 1.5
            ) >= 0.5,
        },
        {
            "rule": "long_sentences",
            "technical_writing_default": "Split prose sentences longer than about 25 words (technical-writing STE).",
            "measured": rhythm["long_sentence_pct"],
            "unit": "% of sentences >= 25 words",
            "sample_share": share_at_least(lambda s: s["metrics"]["long_sentence_pct"], 20.0),
            "override": rhythm["long_sentence_pct"] >= 25.0 or rhythm["sentence_words"]["p75"] > 28.0,
        },
        {
            "rule": "conversational_markers",
            "technical_writing_default": "Skip colloquialisms and conversational filler (technical-writing Global English).",
            "measured": discourse["conversational"],
            "unit": "per 1k words",
            "sample_share": share_at_least(lambda s: s["metrics"]["discourse_per_1k"]["conversational"], 3.0),
            "override": discourse["conversational"] >= 4.0 and share_at_least(
                lambda s: s["metrics"]["discourse_per_1k"]["conversational"], 3.0
            ) >= 0.5,
        },
        {
            "rule": "first_person_perspective",
            "technical_writing_default": "Address the reader as 'you' rather than writing in first-person singular (technical-writing Google style).",
            "measured": stance["first_person_singular_per_1k"],
            "unit": "per 1k words",
            "sample_share": share_at_least(lambda s: s["metrics"]["first_person_singular_per_1k"], 8.0),
            "override": stance["first_person_singular_per_1k"] >= 12.0 and share_at_least(
                lambda s: s["metrics"]["first_person_singular_per_1k"], 8.0
            ) >= 0.5,
        },
        {
            "rule": "exclamations",
            "technical_writing_default": "Keep prose dry and measured without frequent exclamation marks.",
            "measured": stance["exclamation_sentence_pct"],
            "unit": "% of sentences",
            "sample_share": share_at_least(lambda s: s["metrics"]["exclamation_sentence_pct"], 4.0),
            "override": stance["exclamation_sentence_pct"] >= 5.0 and share_at_least(
                lambda s: s["metrics"]["exclamation_sentence_pct"], 4.0
            ) >= 0.5,
        },
    ]
    return {
        "overrides": [c for c in checks if c["override"]],
        "aligned": [c for c in checks if not c["override"]],
    }


def build_profile(analyzed_samples, skipped_samples):
    total_words = sum(s["word_count"] for s in analyzed_samples)
    total_sentences = sum(s["sentence_count"] for s in analyzed_samples)
    total_paragraphs = sum(s["paragraph_count"] for s in analyzed_samples)
    scale = 1000.0 / total_words if total_words else 0.0

    all_sent_lengths = [n for s in analyzed_samples for n in s["sentence_lengths"]]
    all_deltas = [d for s in analyzed_samples for d in s["adjacent_deltas"]]
    all_para_sents = [n for s in analyzed_samples for n in s["para_sentence_counts"]]
    all_para_words = [n for s in analyzed_samples for n in s["para_word_counts"]]
    all_paren_lengths = [n for s in analyzed_samples for n in s["parenthetical_lengths"]]
    all_words = [w for s in analyzed_samples for w in s["prose_words"]]

    sent_stats = summary_stats(all_sent_lengths)
    sent_cv = round(sent_stats["sd"] / sent_stats["mean"], 3) if sent_stats["mean"] > 0 else 0.0

    punct_totals = Counter()
    struct_totals = Counter()
    openers_total = Counter()
    func_totals = Counter()
    discourse_totals = {cat: Counter() for cat in DISCOURSE_MARKERS}
    corpus_unslop_terms = Counter()
    ngram_totals = Counter()
    ngram_doc_freq = Counter()

    for s in analyzed_samples:
        punct_totals.update(s["punct_counts"])
        struct_totals.update(s["structure_counts"])
        openers_total.update(s["openers"])
        func_totals.update(s["func_counts"])
        corpus_unslop_terms.update(s["unslop_hits"])
        for cat in DISCOURSE_MARKERS:
            discourse_totals[cat].update(s["discourse_hits"][cat])
        ngram_totals.update(s["ngrams"])
        for gram in s["ngrams"]:
            ngram_doc_freq[gram] += 1

    sample_count = len(analyzed_samples)
    min_df = 2 if sample_count >= 3 else 1
    min_count = 2 if sample_count >= 3 else 3
    recurring = [
        {"phrase": gram, "count": count, "samples": ngram_doc_freq[gram]}
        for gram, count in ngram_totals.most_common(200)
        if ngram_doc_freq[gram] >= min_df and count >= min_count
    ][:15]

    total_contractions = sum(s["contraction_count"] for s in analyzed_samples)
    total_uncontracted = sum(s["uncontracted_count"] for s in analyzed_samples)
    c_denom = total_contractions + total_uncontracted
    contraction_rate = round(total_contractions / c_denom, 4) if c_denom >= 2 else None

    total_first_sg = sum(s["first_sg"] for s in analyzed_samples)
    total_first_pl = sum(s["first_pl"] for s in analyzed_samples)
    total_second = sum(s["second_p"] for s in analyzed_samples)
    pronoun_total = total_first_sg + total_first_pl + total_second

    char_lengths = [len(w.replace("'", "")) for w in all_words]
    mean_word_chars = round(sum(char_lengths) / total_words, 2) if total_words else 0.0

    warnings = []
    if total_words < 300:
        sufficiency = "insufficient"
        warnings.append(
            f"Corpus has only {total_words} prose words (minimum 300 needed; target 1,500+ across 3+ samples)."
        )
    elif total_words < 1500 or sample_count < 3:
        sufficiency = "thin"
        warnings.append(
            f"Thin corpus ({total_words} prose words across {sample_count} sample(s)); target 1,500+ words and 3+ samples."
        )
    else:
        sufficiency = "sufficient"

    per_sample_medians = [s["metrics"]["sentence_median"] for s in analyzed_samples]
    per_sample_contractions = [
        s["metrics"]["contraction_rate"]
        for s in analyzed_samples
        if s["metrics"]["contraction_rate"] is not None
    ]
    register_mixed = False
    if sample_count >= 3:
        sent_iqr = percentile(per_sample_medians, 0.75) - percentile(per_sample_medians, 0.25)
        if sent_iqr >= 8.0 or (max(per_sample_medians) - min(per_sample_medians)) >= 14.0:
            register_mixed = True
            warnings.append(
                "Wide sentence-length spread across samples "
                f"(medians {min(per_sample_medians):.1f} to {max(per_sample_medians):.1f}); "
                "document separate registers instead of averaging."
            )
    if len(per_sample_contractions) >= 3:
        if (max(per_sample_contractions) - min(per_sample_contractions)) >= 0.45:
            register_mixed = True
            warnings.append(
                "Wide contraction-rate spread across samples "
                f"({min(per_sample_contractions):.0%} to {max(per_sample_contractions):.0%}); "
                "check whether the corpus mixes formal and casual genres."
            )

    profile = {
        "schema_version": 1,
        "corpus": {
            "sample_count": sample_count,
            "skipped_count": len(skipped_samples),
            "skipped_samples": skipped_samples,
            "total_words": total_words,
            "total_sentences": total_sentences,
            "total_paragraphs": total_paragraphs,
            "words_per_sample": compact_spread([s["word_count"] for s in analyzed_samples]),
            "sufficiency": sufficiency,
            "register_mixed": register_mixed,
            "warnings": warnings,
        },
        "rhythm": {
            "sentence_words": sent_stats,
            "sentence_length_cv": sent_cv,
            "adjacent_sentence_delta": round(sum(all_deltas) / len(all_deltas), 2) if all_deltas else 0.0,
            "short_sentence_pct": (
                round(100.0 * sum(s["short_sents"] for s in analyzed_samples) / total_sentences, 1)
                if total_sentences else 0.0
            ),
            "long_sentence_pct": (
                round(100.0 * sum(s["long_sents"] for s in analyzed_samples) / total_sentences, 1)
                if total_sentences else 0.0
            ),
            "paragraph_sentences": compact_spread(all_para_sents),
            "paragraph_words": compact_spread(all_para_words),
            "single_sentence_paragraph_pct": (
                round(100.0 * sum(s["single_sent_paras"] for s in analyzed_samples) / total_paragraphs, 1)
                if total_paragraphs else 0.0
            ),
        },
        "punctuation_per_1k": {k: round(punct_totals[k] * scale, 2) for k in analyzed_samples[0]["punct_counts"]},
        "parenthetical_median_words": round(percentile(all_paren_lengths, 0.50), 1) if all_paren_lengths else 0.0,
        "voice_and_stance": {
            "first_person_singular_per_1k": round(total_first_sg * scale, 2),
            "first_person_plural_per_1k": round(total_first_pl * scale, 2),
            "second_person_per_1k": round(total_second * scale, 2),
            "pronoun_mix_pct": {
                "first_singular": round(100.0 * total_first_sg / pronoun_total, 1) if pronoun_total else 0.0,
                "first_plural": round(100.0 * total_first_pl / pronoun_total, 1) if pronoun_total else 0.0,
                "second": round(100.0 * total_second / pronoun_total, 1) if pronoun_total else 0.0,
            },
            "contraction_rate": contraction_rate,
            "contractions_per_1k": round(total_contractions * scale, 2),
            "sentence_initial_conjunction_pct": (
                round(100.0 * sum(s["initial_conj"] for s in analyzed_samples) / total_sentences, 1)
                if total_sentences else 0.0
            ),
            "question_sentence_pct": (
                round(100.0 * sum(s["question_sents"] for s in analyzed_samples) / total_sentences, 1)
                if total_sentences else 0.0
            ),
            "exclamation_sentence_pct": (
                round(100.0 * sum(s["exclamation_sents"] for s in analyzed_samples) / total_sentences, 1)
                if total_sentences else 0.0
            ),
            "top_sentence_openers": [
                {"word": word, "pct": round(100.0 * count / total_sentences, 1)}
                for word, count in openers_total.most_common(10)
            ] if total_sentences else [],
        },
        "lexicon": {
            "mean_word_chars": mean_word_chars,
            "short_word_pct": (
                round(100.0 * sum(1 for c in char_lengths if c <= 4) / total_words, 1)
                if total_words else 0.0
            ),
            "long_word_pct": (
                round(100.0 * sum(1 for c in char_lengths if c >= 7) / total_words, 1)
                if total_words else 0.0
            ),
            "mattr_100": compute_mattr(all_words, window=100),
            "yules_k": compute_yules_k(all_words),
            "discourse_per_1k": {
                cat: round(sum(discourse_totals[cat].values()) * scale, 2)
                for cat in DISCOURSE_MARKERS
            },
            "discourse_top_terms": {
                cat: [term for term, _ in discourse_totals[cat].most_common(6)]
                for cat in DISCOURSE_MARKERS
            },
            "top_function_words": [
                {"word": w, "per_1k": round(c * scale, 2)}
                for w, c in func_totals.most_common(20)
            ],
            "recurring_phrases": recurring,
            "corpus_unslop_terms": sorted(corpus_unslop_terms.keys()),
        },
        "structure_per_1k": {
            k: round(struct_totals[k] * scale, 2)
            for k in (
                "headings", "bullet_items", "numbered_items", "code_blocks",
                "inline_code", "links", "blockquotes", "bold", "italic",
            )
        },
        "samples": [
            {
                "name": s["name"],
                "word_count": s["word_count"],
                "sentence_count": s["sentence_count"],
                "metrics": s["metrics"],
            }
            for s in analyzed_samples
        ],
    }
    profile["technical_writing_tensions"] = detect_technical_writing_tensions(profile, analyzed_samples)
    return profile


def collect_inputs(paths):
    """Return list of (safe_name, raw_text, is_html)."""
    items = []
    for raw_path in paths:
        if raw_path == "-":
            items.append(("stdin", sys.stdin.read(), False))
            continue
        if not os.path.exists(raw_path):
            raise FileNotFoundError(f"Input path does not exist: {raw_path}")
        if os.path.isfile(raw_path):
            ext = os.path.splitext(raw_path)[1].lower()
            with open(raw_path, encoding="utf-8", errors="replace") as f:
                items.append((os.path.basename(raw_path), f.read(), ext in {".html", ".htm"}))
        else:
            base = os.path.abspath(raw_path)
            for root, dirs, files in os.walk(base):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
                for fn in sorted(files):
                    if fn.startswith("."):
                        continue
                    ext = os.path.splitext(fn)[1].lower()
                    if ext not in SUPPORTED_EXTS:
                        continue
                    full = os.path.join(root, fn)
                    rel = os.path.relpath(full, base).replace(os.sep, "/")
                    with open(full, encoding="utf-8", errors="replace") as f:
                        items.append((rel, f.read(), ext in {".html", ".htm"}))
    return items


def format_profile_markdown(profile):
    c = profile["corpus"]
    r = profile["rhythm"]
    p = profile["punctuation_per_1k"]
    v = profile["voice_and_stance"]
    lex = profile["lexicon"]
    st = profile["structure_per_1k"]
    t = profile["technical_writing_tensions"]

    lines = [
        "# Stylometry profile",
        "",
        f"- **Corpus:** {c['total_words']} prose words, {c['total_sentences']} sentences, "
        f"{c['total_paragraphs']} paragraphs across {c['sample_count']} sample(s) "
        f"(sufficiency: `{c['sufficiency']}`).",
    ]
    for warn in c["warnings"]:
        lines.append(f"- **Warning:** {warn}")

    sw = r["sentence_words"]
    ps = r["paragraph_sentences"]
    lines.extend([
        "",
        "## Rhythm",
        f"- Sentence length: median {sw['median']} words (IQR {sw['p25']} to {sw['p75']}, "
        f"p10 {sw['p10']}, p90 {sw['p90']}, mean {sw['mean']}, sd {sw['sd']}).",
        f"- Burstiness: CV {r['sentence_length_cv']}, adjacent sentence delta {r['adjacent_sentence_delta']} words.",
        f"- Short sentences (<= 8 words): {r['short_sentence_pct']}%. Long sentences (>= 25 words): {r['long_sentence_pct']}%.",
        f"- Paragraphs: median {ps['median']} sentences (IQR {ps['p25']} to {ps['p75']}), "
        f"single-sentence paragraphs {r['single_sentence_paragraph_pct']}%.",
        "",
        "## Punctuation (per 1,000 words)",
        f"- Commas {p['comma']}, em dashes {p['em_dash']}, semicolons {p['semicolon']}, "
        f"colons {p['colon']} (mid-sentence {p['mid_sentence_colon']}), parentheses {p['parentheses']} "
        f"(median {profile['parenthetical_median_words']} words), questions {p['question']}, "
        f"exclamations {p['exclamation']}, ellipses {p['ellipsis']}.",
    ])
    cr_str = f"{v['contraction_rate']:.0%}" if v["contraction_rate"] is not None else "n/a"
    lines.extend([
        "",
        "## Voice and stance",
        f"- Pronouns per 1k: I/me/my {v['first_person_singular_per_1k']} ({v['pronoun_mix_pct']['first_singular']}%), "
        f"we/us/our {v['first_person_plural_per_1k']} ({v['pronoun_mix_pct']['first_plural']}%), "
        f"you/your {v['second_person_per_1k']} ({v['pronoun_mix_pct']['second']}%).",
        f"- Contraction rate: {cr_str} ({v['contractions_per_1k']} per 1k words).",
        f"- Sentence-initial conjunctions (And/But/So/Or/Yet): {v['sentence_initial_conjunction_pct']}%.",
        f"- Questions: {v['question_sentence_pct']}% of sentences. Exclamations: {v['exclamation_sentence_pct']}%.",
    ])
    if v["top_sentence_openers"]:
        openers = ", ".join(f"`{o['word']}` ({o['pct']}%)" for o in v["top_sentence_openers"][:8])
        lines.append(f"- Top sentence openers: {openers}.")

    lines.extend([
        "",
        "## Lexicon and discourse",
        f"- Word length: mean {lex['mean_word_chars']} chars (<= 4 chars: {lex['short_word_pct']}%, >= 7 chars: {lex['long_word_pct']}%).",
        f"- Lexical diversity: MATTR-100 {lex['mattr_100']}, Yule's K {lex['yules_k']}.",
        f"- Discourse markers per 1k: hedges {lex['discourse_per_1k']['hedges']}, "
        f"boosters {lex['discourse_per_1k']['boosters']}, contrast {lex['discourse_per_1k']['contrast']}, "
        f"conversational {lex['discourse_per_1k']['conversational']}.",
    ])
    if lex["recurring_phrases"]:
        phrases = ", ".join(
            f'"{item["phrase"]}" ({item["count"]}x/{item["samples"]}s)'
            for item in lex["recurring_phrases"][:10]
        )
        lines.append(f"- Recurring phrases: {phrases}.")

    lines.extend([
        "",
        "## Document structure (per 1,000 words)",
        f"- Headings {st['headings']}, bullets {st['bullet_items']}, numbered items {st['numbered_items']}, "
        f"code blocks {st['code_blocks']}, inline code {st['inline_code']}, links {st['links']}, "
        f"bold {st['bold']}, italic {st['italic']}.",
        "",
        "## Technical-writing boundary",
    ])
    if t["overrides"]:
        lines.append("Measured overrides (corpus consistently diverges from `technical-writing`):")
        for item in t["overrides"]:
            lines.append(
                f"- `{item['rule']}`: {item['measured']} {item['unit']} "
                f"(present in {item['sample_share']:.0%} of samples)."
            )
    else:
        lines.append("- No consistent overrides detected. Delegate all quality and punctuation rules to `technical-writing`.")
    aligned_names = ", ".join(f"`{item['rule']}`" for item in t["aligned"])
    lines.append(f"- Aligned with `technical-writing` (do not restate): {aligned_names}.")

    lines.extend([
        "",
        "## Per-sample spread",
        "| Sample | Words | Sent med | Contractions | Em-dash/1k | 1st-sg/1k |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for s in profile["samples"]:
        m = s["metrics"]
        cr = f"{m['contraction_rate']:.0%}" if m["contraction_rate"] is not None else "n/a"
        lines.append(
            f"| {s['name']} | {s['word_count']} | {m['sentence_median']} | "
            f"{cr} | {m['punctuation_per_1k']['em_dash']} | {m['first_person_singular_per_1k']} |"
        )
    return "\n".join(lines) + "\n"


COMPARE_SPECS = [
    ("sentence_median", "Sentence median (words)", lambda m: m["sentence_median"], 3.0),
    ("short_sentence_pct", "Short sentences (%)", lambda m: m["short_sentence_pct"], 8.0),
    ("long_sentence_pct", "Long sentences (%)", lambda m: m["long_sentence_pct"], 8.0),
    ("sentence_cv", "Sentence burstiness (CV)", lambda m: m["sentence_cv"], 0.15),
    ("paragraph_sentences_median", "Paragraph median (sents)", lambda m: m["paragraph_sentences_median"], 1.0),
    ("single_sentence_paragraph_pct", "Single-sentence paras (%)", lambda m: m["single_sentence_paragraph_pct"], 12.0),
    ("contraction_rate", "Contraction rate", lambda m: m["contraction_rate"], 0.15),
    ("first_person_singular_per_1k", "First-person singular (/1k)", lambda m: m["first_person_singular_per_1k"], 5.0),
    ("first_person_plural_per_1k", "First-person plural (/1k)", lambda m: m["first_person_plural_per_1k"], 5.0),
    ("second_person_per_1k", "Second-person (/1k)", lambda m: m["second_person_per_1k"], 6.0),
    ("sentence_initial_conjunction_pct", "Initial conjunctions (%)", lambda m: m["sentence_initial_conjunction_pct"], 6.0),
    ("em_dash", "Em dashes (/1k)", lambda m: m["punctuation_per_1k"]["em_dash"], 2.5),
    ("semicolon", "Semicolons (/1k)", lambda m: m["punctuation_per_1k"]["semicolon"], 1.5),
    ("parentheses", "Parentheses (/1k)", lambda m: m["punctuation_per_1k"]["parentheses"], 3.0),
    ("question_sentence_pct", "Questions (% sents)", lambda m: m["question_sentence_pct"], 6.0),
    ("exclamation_sentence_pct", "Exclamations (% sents)", lambda m: m["exclamation_sentence_pct"], 4.0),
    ("mean_word_chars", "Mean word length (chars)", lambda m: m["mean_word_chars"], 0.35),
    ("mattr_100", "Lexical diversity (MATTR)", lambda m: m["mattr_100"], 0.06),
]


def profile_target_value(profile, key):
    r = profile["rhythm"]
    v = profile["voice_and_stance"]
    lex = profile["lexicon"]
    p = profile["punctuation_per_1k"]
    mapping = {
        "sentence_median": r["sentence_words"]["median"],
        "short_sentence_pct": r["short_sentence_pct"],
        "long_sentence_pct": r["long_sentence_pct"],
        "sentence_cv": r["sentence_length_cv"],
        "paragraph_sentences_median": r["paragraph_sentences"]["median"],
        "single_sentence_paragraph_pct": r["single_sentence_paragraph_pct"],
        "contraction_rate": v["contraction_rate"],
        "first_person_singular_per_1k": v["first_person_singular_per_1k"],
        "first_person_plural_per_1k": v["first_person_plural_per_1k"],
        "second_person_per_1k": v["second_person_per_1k"],
        "sentence_initial_conjunction_pct": v["sentence_initial_conjunction_pct"],
        "em_dash": p["em_dash"],
        "semicolon": p["semicolon"],
        "parentheses": p["parentheses"],
        "question_sentence_pct": v["question_sentence_pct"],
        "exclamation_sentence_pct": v["exclamation_sentence_pct"],
        "mean_word_chars": lex["mean_word_chars"],
        "mattr_100": lex["mattr_100"],
    }
    return mapping[key]


def compare_draft(profile, draft_name, raw_text, is_html=False):
    sample = analyze_sample(draft_name, raw_text, is_html=is_html)
    samples = profile.get("samples", [])
    rows = []

    for key, label, getter, min_pad in COMPARE_SPECS:
        draft_val = getter(sample["metrics"])
        target_val = profile_target_value(profile, key)
        if draft_val is None or target_val is None:
            continue

        sample_vals = [getter(s["metrics"]) for s in samples if getter(s["metrics"]) is not None]
        if len(sample_vals) >= 3:
            p25 = percentile(sample_vals, 0.25)
            p75 = percentile(sample_vals, 0.75)
            pad = max(0.5 * (p75 - p25), min_pad)
            low = max(0.0, round(p25 - pad, 3))
            high = round(p75 + pad, 3)
        else:
            pad = max(abs(target_val) * 0.25, min_pad)
            low = max(0.0, round(target_val - pad, 3))
            high = round(target_val + pad, 3)

        if key == "contraction_rate" or key == "mattr_100":
            high = min(1.0, high)

        if draft_val < low:
            status = "low"
        elif draft_val > high:
            status = "high"
        else:
            status = "in-band"

        rows.append({
            "metric": key,
            "label": label,
            "draft": round(draft_val, 3),
            "target": round(target_val, 3),
            "band": [low, high],
            "status": status,
        })

    allowed_corpus_terms = set(profile.get("lexicon", {}).get("corpus_unslop_terms", []))
    ai_tells = [
        {"term": term, "count": count}
        for term, count in sample["unslop_hits"].items()
        if term not in allowed_corpus_terms
    ]

    in_band = sum(1 for row in rows if row["status"] == "in-band")
    out_of_band = [row for row in rows if row["status"] != "in-band"]
    warnings = []
    if sample["word_count"] < 150:
        warnings.append(
            f"Draft is short ({sample['word_count']} prose words); per-1k rates are noisy under 150 words."
        )

    return {
        "draft": draft_name,
        "word_count": sample["word_count"],
        "sentence_count": sample["sentence_count"],
        "in_band": in_band,
        "total_checked": len(rows),
        "out_of_band_count": len(out_of_band),
        "ai_tells": ai_tells,
        "warnings": warnings,
        "metrics": rows,
    }


def format_compare_markdown(result):
    lines = [
        f"# Stylometry comparison: {result['draft']}",
        "",
        f"- **Draft size:** {result['word_count']} prose words, {result['sentence_count']} sentences.",
        f"- **Band fit:** {result['in_band']}/{result['total_checked']} metrics in band "
        f"({result['out_of_band_count']} out of band).",
    ]
    for warn in result["warnings"]:
        lines.append(f"- **Warning:** {warn}")
    if result["ai_tells"]:
        tells = ", ".join(f"`{t['term']}` ({t['count']}x)" for t in result["ai_tells"])
        lines.append(f"- **AI tells (unslop):** {tells}.")
    else:
        lines.append("- **AI tells (unslop):** none detected.")

    lines.extend([
        "",
        "| Metric | Draft | Target | Band | Status |",
        "| --- | ---: | ---: | --- | --- |",
    ])
    for row in result["metrics"]:
        lo, hi = row["band"]
        lines.append(
            f"| {row['label']} | {row['draft']} | {row['target']} | {lo} to {hi} | {row['status']} |"
        )
    return "\n".join(lines) + "\n"


def cmd_measure(args):
    inputs = collect_inputs(args.paths)
    analyzed = []
    skipped = []
    for name, raw_text, is_html in inputs:
        sample = analyze_sample(name, raw_text, is_html=is_html)
        if sample["word_count"] < args.min_words:
            skipped.append({"name": name, "word_count": sample["word_count"]})
        else:
            analyzed.append(sample)

    if not analyzed:
        print(
            f"No samples met --min-words {args.min_words} (checked {len(inputs)} input(s)).",
            file=sys.stderr,
        )
        return 1

    profile = build_profile(analyzed, skipped)
    if args.out:
        out_dir = os.path.dirname(os.path.abspath(args.out))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2)
            f.write("\n")

    if args.format == "json":
        print(json.dumps(profile, indent=2))
    else:
        print(format_profile_markdown(profile), end="")
    return 0


def cmd_compare(args):
    with open(args.profile, encoding="utf-8") as f:
        profile = json.load(f)
    if args.draft == "-":
        name, raw_text, is_html = "stdin", sys.stdin.read(), False
    else:
        if not os.path.isfile(args.draft):
            print(f"Draft file does not exist: {args.draft}", file=sys.stderr)
            return 1
        ext = os.path.splitext(args.draft)[1].lower()
        with open(args.draft, encoding="utf-8", errors="replace") as f:
            name, raw_text, is_html = os.path.basename(args.draft), f.read(), ext in {".html", ".htm"}

    result = compare_draft(profile, name, raw_text, is_html=is_html)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(format_compare_markdown(result), end="")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Measure writing-style metrics for a corpus or compare a draft to a profile."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_measure = sub.add_parser("measure", help="Measure a corpus of writing samples.")
    p_measure.add_argument("paths", nargs="+", help="Files, directories, or '-' for stdin.")
    p_measure.add_argument("--out", help="Write full JSON profile to this path.")
    p_measure.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p_measure.add_argument("--min-words", type=int, default=20, help="Skip samples below this word count.")
    p_measure.set_defaults(func=cmd_measure)

    p_compare = sub.add_parser("compare", help="Compare a draft against a saved profile.json.")
    p_compare.add_argument("--profile", required=True, help="Path to profile.json from measure.")
    p_compare.add_argument("draft", help="Draft file path or '-' for stdin.")
    p_compare.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p_compare.set_defaults(func=cmd_compare)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
