#!/usr/bin/env python3
"""Fetch and clean the pinned four-author public-domain corpus from Project Gutenberg.

Writes cleaned essays into a scratch directory outside git (default: /tmp/giggle-voice-corpus)
with deterministic 70/30 train/heldout splits per author. Zero external dependencies.
"""
import argparse
import os
import re
import sys
import urllib.request

GUTENBERG_URL = "https://www.gutenberg.org/cache/epub/{ebook_id}/pg{ebook_id}.txt"

SOURCES = {
    "wells-barnett": [14975, 14977, 14976],
    "du-bois": [408],
    "keller": [27683, 31622],
    "woolf": [64457],
}


def download_book(ebook_id, cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"pg{ebook_id}.txt")
    if not os.path.isfile(path):
        url = GUTENBERG_URL.format(ebook_id=ebook_id)
        req = urllib.request.Request(url, headers={"User-Agent": "giggle-stack-eval/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        with open(path, "wb") as f:
            f.write(data)
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read().replace("\r\n", "\n").replace("\r", "\n")


def strip_gutenberg_wrapper(raw):
    m1 = re.search(r"\*\*\* START OF THE PROJECT GUTENBERG EBOOK.*?\*\*\*", raw)
    m2 = re.search(r"\*\*\* END OF THE PROJECT GUTENBERG EBOOK.*?\*\*\*", raw)
    if m1 and m2:
        return raw[m1.end() : m2.start()]
    return raw


def clean_chunk(text, drop_indented_quotes=False):
    text = re.sub(r"\[(?:Footnote|Transcriber|Illustration)[^\]]*\]", "", text, flags=re.I | re.S)
    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"(?m)^FOOTNOTE:.*(?:\n.+)*$", "", text)
    # Remove Gutenberg page numbers or illustration brackets.
    text = re.sub(r"\[(?:p\.|pg\.|Page)?\s*\d+\]", "", text, flags=re.I)

    paragraphs = []
    for block in re.split(r"\n\s*\n", text):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        # Drop indented blockquotes (often quoted newspaper clippings or verse epigraphs).
        if drop_indented_quotes and all(re.match(r"^[ \t]{2,}", ln) for ln in lines):
            continue
        # Drop short verse blocks (many short lines with line-initial capitals and no sentence wrap).
        if len(lines) >= 4 and sum(len(ln.strip()) for ln in lines) / len(lines) < 42:
            continue
        joined = " ".join(ln.strip() for ln in lines)
        joined = re.sub(r"_([^_\n]+)_", r"\1", joined)
        joined = re.sub(r"\+([^+\n]+)\+", r"\1", joined)
        joined = re.sub(r"\s+", " ", joined).strip()
        if len(joined.split()) < 12:
            continue
        paragraphs.append(joined)
    return "\n\n".join(paragraphs)


def slice_by_markers(body, markers, drop_indented_quotes=False, min_words=450):
    positions = []
    for slug, pattern in markers:
        matches = list(re.finditer(pattern, body))
        if matches:
            # Use the last match when a title also appears in the table of contents.
            positions.append((matches[-1].start(), matches[-1].end(), slug))
    positions.sort()
    essays = []
    for i, (start, body_start, slug) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(body)
        cleaned = clean_chunk(body[body_start:end], drop_indented_quotes=drop_indented_quotes)
        if len(cleaned.split()) >= min_words:
            essays.append((slug, cleaned))
    return essays


def extract_wells_barnett(cache_dir):
    essays = []

    # Southern Horrors (#14975): skip Preface + Frederick Douglass's letter.
    b1 = strip_gutenberg_wrapper(download_book(14975, cache_dir))
    essays.extend(slice_by_markers(b1, [
        ("sh-01-the-offense", r"(?m)^1\s+_The_\s+OFFENSE\s*$"),
        ("sh-02-black-and-white", r"(?m)^2\s+.*BLACK.*WHITE.*$"),
        ("sh-03-new-cry", r"(?m)^3\s+_The_\s+NEW CRY\s*$"),
        ("sh-04-white-press", r"(?m)^4\s+_The_\s+MALICIOUS.*$"),
        ("sh-05-souths-position", r"(?m)^5\s+_The_\s+SOUTH'S POSITION\s*$"),
        ("sh-06-self-help", r"(?m)^6\s+SELF-HELP\s*$"),
    ], drop_indented_quotes=True, min_words=400))

    # The Red Record (#14977): prose chapters only (skip Douglass's letter and raw statistical tables).
    b2 = strip_gutenberg_wrapper(download_book(14977, cache_dir))
    red_markers = [
        ("rr-01-case-stated", r"(?m)^\s*THE CASE STATED\s*$"),
        ("rr-02-statistics-skip", r"(?m)^\s*LYNCH-LAW STATISTICS\s*$"),
        ("rr-03-lynching-imbeciles", r"(?m)^\s*LYNCHING IMBECILES\s*$"),
        ("rr-04-tortured-texas", r"(?m)^\s*TORTURED AND BURNED IN TEXAS\s*$"),
        ("rr-05-innocent-men", r"(?m)^\s*LYNCHING OF INNOCENT MEN\s*$"),
        ("rr-06-anything-nothing", r"(?m)^\s*LYNCHED FOR ANYTHING OR NOTHING\s*$"),
        ("rr-07-history-cases", r"(?m)^\s*HISTORY OF SOME CASES OF RAPE\s*$"),
        ("rr-08-crusade-justified", r"(?m)^\s*THE CRUSADE JUSTIFIED\s*$"),
        ("rr-09-miss-willard", r"(?m)^\s*MISS WILLARD'S ATTITUDE\s*$"),
        ("rr-10-record-1894-skip", r"(?m)^\s*LYNCHING RECORD FOR 1894\s*$"),
        ("rr-11-the-remedy", r"(?m)^\s*THE REMEDY\s*$"),
    ]
    for slug, text in slice_by_markers(b2, red_markers, drop_indented_quotes=True, min_words=450):
        if not slug.endswith("-skip"):
            essays.append((slug, text))

    # Mob Rule in New Orleans (#14976): prose analysis sections, skip raw lynching list.
    b3 = strip_gutenberg_wrapper(download_book(14976, cache_dir))
    mob_markers = [
        ("mr-01-introduction", r"(?m)^\s*\+INTRODUCTION\+\s*$"),
        ("mr-02-mob-rule", r"(?m)^\s*MOB RULE IN NEW ORLEANS\s*$"),
        ("mr-03-was-charles", r"(?m)^\s*\+WAS CHARLES A DESPERADO\?\+\s*$"),
        ("mr-04-self-defense", r"(?m)^\s*\+DIED IN SELF-DEFENSE\+\s*$"),
        ("mr-05-burning-alive", r"(?m)^\s*\+BURNING HUMAN BEINGS ALIVE\s*\+\s*$"),
        ("mr-06-record-skip", r"(?m)^\s*\+LYNCHING RECORD\+\s*$"),
    ]
    for slug, text in slice_by_markers(b3, mob_markers, drop_indented_quotes=True, min_words=450):
        if not slug.endswith("-skip"):
            essays.append((slug, text))

    return essays


def extract_du_bois(cache_dir):
    # The Souls of Black Folk (#408): 13 nonfiction essays (skip XIII, Of the Coming of John, fiction).
    b = strip_gutenberg_wrapper(download_book(408, cache_dir))
    romans = [
        ("souls-01-spiritual-strivings", "I"),
        ("souls-02-dawn-of-freedom", "II"),
        ("souls-03-booker-t-washington", "III"),
        ("souls-04-meaning-of-progress", "IV"),
        ("souls-05-wings-of-atalanta", "V"),
        ("souls-06-training-of-black-men", "VI"),
        ("souls-07-black-belt", "VII"),
        ("souls-08-golden-fleece", "VIII"),
        ("souls-09-sons-of-master", "IX"),
        ("souls-10-faith-of-fathers", "X"),
        ("souls-11-passing-first-born", "XI"),
        ("souls-12-alexander-crummell", "XII"),
        ("souls-13-coming-of-john-skip", "XIII"),
        ("souls-14-sorrow-songs", "XIV"),
    ]
    markers = [(slug, rf"(?m)^{num}\.\s*$") for slug, num in romans]
    return [
        (slug, text)
        for slug, text in slice_by_markers(b, markers, drop_indented_quotes=True, min_words=500)
        if not slug.endswith("-skip")
    ]


def extract_keller(cache_dir):
    essays = []
    # The World I Live In (#27683): 14 prose essays (stop before the poem A Chant of Darkness).
    b1 = strip_gutenberg_wrapper(download_book(27683, cache_dir))
    markers = [
        ("wili-01-seeing-hand", r"(?m)^\s*THE SEEING HAND\s*$"),
        ("wili-02-hands-of-others", r"(?m)^\s*THE HANDS OF OTHERS\s*$"),
        ("wili-03-hand-of-race", r"(?m)^\s*THE HAND OF THE RACE\s*$"),
        ("wili-04-power-of-touch", r"(?m)^\s*THE POWER OF TOUCH\s*$"),
        ("wili-05-finer-vibrations", r"(?m)^\s*THE FINER VIBRATIONS\s*$"),
        ("wili-06-smell", r"(?m)^\s*SMELL, THE FALLEN ANGEL\s*$"),
        ("wili-07-relative-values", r"(?m)^\s*RELATIVE VALUES OF THE SENSES\s*$"),
        ("wili-08-five-sensed-world", r"(?m)^\s*THE FIVE-SENSED WORLD\s*$"),
        ("wili-09-inward-visions", r"(?m)^\s*INWARD VISIONS\s*$"),
        ("wili-10-analogies", r"(?m)^\s*ANALOGIES IN SENSE PERCEPTION\s*$"),
        ("wili-11-before-soul-dawn", r"(?m)^\s*BEFORE THE SOUL DAWN\s*$"),
        ("wili-12-larger-sanctions", r"(?m)^\s*THE LARGER SANCTIONS\s*$"),
        ("wili-13-dream-world", r"(?m)^\s*THE DREAM WORLD\s*$"),
        ("wili-14-dreams-reality", r"(?m)^\s*DREAMS AND REALITY\s*$"),
        ("wili-15-waking-dream", r"(?m)^\s*A WAKING DREAM\s*$"),
        ("wili-16-chant-skip", r"(?m)^\s*A CHANT OF DARKNESS\s*$"),
    ]
    for slug, text in slice_by_markers(b1, markers, drop_indented_quotes=True, min_words=450):
        if not slug.endswith("-skip"):
            essays.append((slug, text))

    # Optimism (#31622): standalone essay.
    b2 = strip_gutenberg_wrapper(download_book(31622, cache_dir))
    opt = clean_chunk(b2, drop_indented_quotes=True)
    if len(opt.split()) >= 500:
        essays.append(("opt-01-optimism", opt))
    return essays


def extract_woolf(cache_dir):
    # The Common Reader (#64457): standalone literary essays marked with _Title_.
    b = strip_gutenberg_wrapper(download_book(64457, cache_dir))
    # Skip front matter and _CONTENTS_.
    start = b.find("_The Common Reader_")
    if start != -1:
        b = b[start:]
    markers = [
        ("cr-01-pastons-chaucer", r"(?m)^\s*_The Pastons and Chaucer_\s*$"),
        ("cr-02-not-knowing-greek", r"(?m)^\s*_On Not Knowing Greek_\s*$"),
        ("cr-03-elizabethan-lumber", r"(?m)^\s*_The Elizabethan Lumber Room_\s*$"),
        ("cr-04-elizabethan-play", r"(?m)^\s*_Notes on an Elizabethan Play_\s*$"),
        ("cr-05-montaigne", r"(?m)^\s*_Montaigne_\s*$"),
        ("cr-06-duchess-newcastle", r"(?m)^\s*_The Duchess of Newcastle_\s*$"),
        ("cr-07-evelyn", r"(?m)^\s*_Rambling Round Evelyn_\s*$"),
        ("cr-08-defoe", r"(?m)^\s*_Defoe_\s*$"),
        ("cr-09-addison", r"(?m)^\s*_Addison_\s*$"),
        ("cr-10-lives-obscure", r"(?m)^\s*_The Lives of the Obscure_\s*$"),
        ("cr-11-jane-austen", r"(?m)^\s*_Jane Austen_\s*$"),
        ("cr-12-modern-fiction", r"(?m)^\s*_Modern Fiction_\s*$"),
        ("cr-13-jane-eyre", r"(?m)^\s*_[\"\u201c]Jane Eyre[\"\u201d] and [\"\u201c]Wuthering Heights[\"\u201d]_\s*$"),
        ("cr-14-george-eliot", r"(?m)^\s*_George Eliot_\s*$"),
        ("cr-15-russian-point-view", r"(?m)^\s*_The Russian Point of View_\s*$"),
        ("cr-16-outlines", r"(?m)^\s*_Outlines_\s*$"),
        ("cr-17-patron-crocus", r"(?m)^\s*_The Patron and the Crocus_\s*$"),
        ("cr-18-modern-essay", r"(?m)^\s*_The Modern Essay_\s*$"),
        ("cr-19-joseph-conrad", r"(?m)^\s*_Joseph Conrad_\s*$"),
        ("cr-20-contemporary", r"(?m)^\s*_How It Strikes a Contemporary_\s*$"),
    ]
    return slice_by_markers(b, markers, drop_indented_quotes=True, min_words=500)


EXTRACTORS = {
    "wells-barnett": extract_wells_barnett,
    "du-bois": extract_du_bois,
    "keller": extract_keller,
    "woolf": extract_woolf,
}


def write_split(out_dir, author, essays, heldout_ratio=0.30):
    all_dir = os.path.join(out_dir, "all", author)
    train_dir = os.path.join(out_dir, "train", author)
    heldout_dir = os.path.join(out_dir, "heldout", author)
    for d in (all_dir, train_dir, heldout_dir):
        os.makedirs(d, exist_ok=True)

    # Deterministic stride split across chronological/book order so both splits span the author's books.
    n = len(essays)
    n_held = max(1, round(n * heldout_ratio))
    step = n / n_held
    held_indices = {int(round(i * step + step / 2)) % n for i in range(n_held)}
    while len(held_indices) < n_held:
        for idx in range(n):
            if idx not in held_indices:
                held_indices.add(idx)
                break

    train_count = 0
    held_count = 0
    total_words = 0
    for idx, (slug, text) in enumerate(essays):
        content = f"# {slug}\n\n{text}\n"
        total_words += len(text.split())
        with open(os.path.join(all_dir, f"{slug}.md"), "w", encoding="utf-8") as f:
            f.write(content)
        target = heldout_dir if idx in held_indices else train_dir
        if idx in held_indices:
            held_count += 1
        else:
            train_count += 1
        with open(os.path.join(target, f"{slug}.md"), "w", encoding="utf-8") as f:
            f.write(content)
    return len(essays), train_count, held_count, total_words


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fetch and split the 4-author Project Gutenberg eval corpus.")
    parser.add_argument(
        "--out",
        default="/tmp/giggle-voice-corpus",
        help="Output directory outside git (default: /tmp/giggle-voice-corpus).",
    )
    parser.add_argument("--cache", help="Directory for cached Gutenberg downloads (default: <out>/.cache).")
    args = parser.parse_args(argv)

    cache_dir = args.cache or os.path.join(args.out, ".cache")
    print(f"Writing cleaned corpus to {args.out}\n")
    print("| Author | Samples | Train | Held-out | Prose words |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for author, fn in EXTRACTORS.items():
        essays = fn(cache_dir)
        if len(essays) < 4:
            print(f"ERROR: extracted only {len(essays)} essays for {author}", file=sys.stderr)
            return 1
        total, n_train, n_held, words = write_split(args.out, author, essays)
        print(f"| {author} | {total} | {n_train} | {n_held} | {words} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
