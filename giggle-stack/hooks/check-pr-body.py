#!/usr/bin/env python3
"""Block a PR or MR body that skips the pr-description template.

One script for Claude Code, Codex, Cursor, and Antigravity. It reads the hook
JSON on stdin, finds the body of a `gh pr create|edit`, `glab mr create|update`,
or a GitHub or GitLab MCP create or update call, and checks for the H2 headings
(## Why, ## Summary, ## Evidence, ## Risk). A bad body is blocked: Cursor and
Antigravity get a JSON deny, Claude Code and Codex get exit code 2 with the
message on stderr. Anything the script cannot read is allowed, and the reason
goes to stderr and to the file named by PR_DESCRIPTION_HOOK_LOG. Set
PR_DESCRIPTION_HOOK=off to turn the check off.
"""
import json
import os
import re
import shlex
import sys

HEADINGS = ("Why", "Summary", "Evidence", "Risk")
MCP_TOOLS = {"create_pull_request", "update_pull_request",
             "create_merge_request", "update_merge_request",
             "save_merge_request"}  # GitLab: creates, or updates when merge_request_iid is set
# gh: -b body, -F file. glab: -d description, --description-file.
FLAGS = {
    "gh": {"body": ("-b", "--body"), "file": ("-F", "--body-file"),
           "fill": ("-f", "--fill", "--fill-first", "--fill-verbose"),
           "other": ("-e", "--editor", "-w", "--web", "-T", "--template")},
    "glab": {"body": ("-d", "--description"), "file": ("--description-file",),
             "fill": ("-f", "--fill", "--fill-commit-body", "--fill-description"),
             "other": ("-w", "--web", "--template")},
}
SUBCOMMANDS = {"gh": ("pr", {"create", "new", "edit"}),
               "glab": ("mr", {"create", "new", "update"})}
HEREDOC = re.compile(r"(<<-?[ \t]*(['\"]?)(\w+)\2[^\n]*\n)(.*?)^[ \t]*\3[ \t]*$",
                     re.S | re.M)
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(.*)$")
# A link to an agent conversation: any claude.ai URL but the bare product page, a
# Claude-Session trailer, or the projects attribution marker. tests/test_public_text.py
# runs the same pattern over commits, tracked files, and PR text in CI.
CONVERSATION_LINK = re.compile(
    r"claude\.ai/(?!code/?(?![\w/-]))[\w/-]|^[ \t]*Claude-Session:|claude-projects-attrib(?:ution)",
    re.I | re.M)


class Undeterminable(Exception):
    """The body is not readable from the hook input."""


def note(msg):
    line = "pr-description hook: " + msg
    sys.stderr.write(line + "\n")
    path = os.environ.get("PR_DESCRIPTION_HOOK_LOG")
    if path:
        with open(path, "a") as f:
            f.write(line + "\n")


def split_heredocs(command):
    """Cut heredoc bodies out so shlex sees balanced quotes. Returns the new
    command and a list of (body, line that opens the heredoc, start offset)."""
    found = []

    def cut(m):
        start = command.rfind("\n", 0, m.start()) + 1
        found.append((m.group(4), command[start:m.start()] + m.group(1), start))
        return m.group(1) + "__HEREDOC_%d__\n" % (len(found) - 1) + m.group(3)

    return HEREDOC.sub(cut, command), found


def quoted_end(text, i):
    """Index just past the quoted string at i: '...', "..." or $'...'. -1 if it
    never closes. Only "..." and $'...' honor a backslash."""
    ansi = text.startswith("$'", i)
    q = "'" if ansi else text[i]
    escapes = ansi or q == '"'
    j = i + (2 if ansi else 1)
    while j < len(text):
        if escapes and text[j] == "\\":
            j += 2
            continue
        if text[j] == q:
            return j + 1
        j += 1
    return -1


def word_end(text, i):
    """Index just past the shell word at i. Quoted pieces and backslash escapes
    belong to the word, as in 'can'\\''t' or --body=$'can\\'t'."""
    n = len(text)
    while i < n and text[i] not in " \t\n|&;<>":
        if text[i] == "\\":
            i += 2
        elif text.startswith("$'", i) or text[i] in "'\"":
            end = quoted_end(text, i)
            i = n if end < 0 else end
        else:
            i += 1
    return min(i, n)


def quoted_piece(word):
    """(kind, raw inner text) when the whole word is one closed quoted string."""
    if not word or not (word.startswith("$'") or word[0] in "'\"") or quoted_end(word, 0) != len(word):
        return None
    if word.startswith("$'"):
        return "ansi", word[2:-1]
    return ("single" if word[0] == "'" else "double"), word[1:-1]


def decode_word(word, strict=True):
    """The value bash gives a word built from bare, quoted, and $'...' pieces.
    With strict, a live substitution raises Undeterminable. Otherwise it stays text."""
    out, i, n = [], 0, len(word)
    while i < n:
        c = word[i]
        if c == "\\":
            if word[i + 1:i + 2] != "\n":
                out.append(word[i + 1:i + 2])
            i += 2
            continue
        if word.startswith("$'", i) or c in "'\"":
            end = quoted_end(word, i)
            if end < 0:
                if strict:
                    raise Undeterminable("unbalanced quotes")
                out.append(word[i + 1:])
                break
            kind, inner = quoted_piece(word[i:end])
            if kind == "ansi":
                out.append(decode_ansi_c(inner))
            elif kind == "single":
                out.append(inner)
            elif strict and live_substitution(inner):
                raise Undeterminable("body is a command substitution or variable")
            else:
                out.append(unescape_double(inner))
            i = end
            continue
        if strict and live_substitution(word[i:i + 2]):
            raise Undeterminable("body is a command substitution or variable")
        out.append(c)
        i += 1
    return "".join(out)


def split_statements(text, pipes=False):
    """Split on newlines and shell separators outside quotes. A backslash
    before a newline is a continuation, not a boundary. With pipes=True, yield
    (statement, the statement piped into it or None) instead."""
    parts, buf, i, n = [], [], 0, len(text)
    seps = []
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n:
            if text[i + 1] != "\n":
                buf.append(text[i:i + 2])
            i += 2
            continue
        if text.startswith("$'", i) or c in "'\"":
            end = quoted_end(text, i)
            end = n if end < 0 else end
            buf.append(text[i:end])
            i = end
            continue
        if c in ("\n", ";") or text.startswith("&&", i) or text.startswith("||", i) or c in ("|", "&"):
            if c in ("&", "\n") and not "".join(buf).strip() and seps and seps[-1] == "|":
                i += 1  # `|&` pipes stderr too, and a pipe may wrap to the next line
                continue
            parts.append("".join(buf))
            seps.append("|" if c == "|" and not text.startswith("||", i) else ";")
            buf = []
            i += 2 if text.startswith(("&&", "||"), i) else 1
            continue
        buf.append(c)
        i += 1
    parts.append("".join(buf))
    if not pipes:
        return [p for p in parts if p.strip()]
    out = []
    for k, part in enumerate(parts):
        if part.strip():
            piped = parts[k - 1] if k and seps[k - 1] == "|" and parts[k - 1].strip() else None
            out.append((part, piped))
    return out


def split_pipes(text):
    """Split one pipeline on unquoted `|`. Quotes stay intact."""
    parts, buf, i, n = [], [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n:
            buf.append(text[i:i + 2])
            i += 2
            continue
        if text.startswith("$'", i) or c in "'\"":
            end = quoted_end(text, i)
            end = n if end < 0 else end
            buf.append(text[i:end])
            i = end
            continue
        if c == "|":
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(c)
        i += 1
    parts.append("".join(buf))
    return parts


def read_word(text, i):
    """Read one shell word. Returns (its value, index after it). A substitution
    stays as text, so callers can see it."""
    j = word_end(text, i)
    if j == i:
        return "", i + 1
    return decode_word(text[i:j], strict=False), j


def scan_segment(seg):
    """Words and stdout redirects in one pipeline stage."""
    words, redirects, i, n = [], [], 0, len(seg)
    while i < n:
        while i < n and seg[i] in " \t\n":
            i += 1
        if i >= n:
            break
        if seg[i] in "&|;":
            i += 1
            continue
        if seg[i] == "<":
            i += 1
            while i < n and seg[i] in " \t":
                i += 1
            if i < n and seg[i] not in "&|;":
                _, i = read_word(seg, i)
            continue
        if seg[i] == ">":
            j = i - 1
            while j >= 0 and seg[j].isdigit():
                j -= 1
            fd = "" if j == i - 1 else seg[j + 1:i]
            stdout = fd in ("", "1")
            i += 1
            if i < n and seg[i] == ">":
                arrow = ">>"
                i += 1
            elif i < n and seg[i] == "|":
                arrow = ">"
                i += 1
            else:
                arrow = ">"
            while i < n and seg[i] in " \t":
                i += 1
            if i >= n or seg[i] in "&|;":
                if stdout:
                    redirects.append(("undeterminable", None))
                continue
            text, i = read_word(seg, i)
            if not stdout:
                continue
            if text == "" or re.search(r"[\$`*?\[\]]", text):
                redirects.append(("undeterminable", None))
            else:
                redirects.append(("append" if arrow == ">>" else "write", text))
            continue
        text, i = read_word(seg, i)
        if text:
            words.append(text)
    return words, redirects


def tee_targets(args):
    """Files a `tee` stage writes. `-a` and `--append` append."""
    append, files, undet, i = False, [], False, 0
    while i < len(args):
        text = args[i]
        if text in ("-a", "--append"):
            append = True
        elif text == "--":
            for later in args[i + 1:]:
                if later == "" or re.search(r"[\$`*?\[\]]", later):
                    undet = True
                else:
                    files.append(later)
            break
        elif text.startswith("-") or text == "" or re.search(r"[\$`*?\[\]]", text):
            undet = True
        else:
            files.append(text)
        i += 1
    mode = "append" if append else "write"
    found = [("undeterminable", None)] if undet else []
    found.extend((mode, path) for path in files)
    return found


def writes_from_opener(opener):
    """Writes a heredoc opener performs: redirects on either side of `<<`, and tee."""
    text = re.sub(r"<<-?[ \t]*(['\"]?)\w+\1", " ", opener)
    found = []
    for seg in split_pipes(text):
        words, redirects = scan_segment(seg)
        if words and os.path.basename(words[0]) == "tee":
            found.extend(tee_targets(words[1:]))
        found.extend(redirects)
    return found


def norm_path(path, cwd):
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    return os.path.normpath(path)


def register_writes(statement, cwd, heredocs, writes):
    for m in re.finditer(r"__HEREDOC_(\d+)__", statement):
        body, opener, _pos = heredocs[int(m.group(1))]
        for mode, target in writes_from_opener(opener):
            if mode == "undeterminable":
                writes.append(("undeterminable", None, None))
            else:
                writes.append((mode, norm_path(target, cwd), body))


def register_plain_redirects(statement, cwd, heredocs, writes):
    """A plain write to one literal path. The bytes are unknown.

    A heredoc opener is not a plain write: its placeholder is on the next
    line, and register_writes reads that body. A redirect to any other
    path, including a variable, does not change the check for this file.
    """
    if "__HEREDOC_" in statement:
        return
    stripped = statement.strip()
    for _body, opener, _pos in heredocs:
        if stripped and stripped in opener:
            return
    for seg in split_pipes(statement):
        words, redirects = scan_segment(seg)
        targets = []
        if words and os.path.basename(words[0]) == "tee":
            targets.extend(target for _mode, target in tee_targets(words[1:]) if target)
        targets.extend(target for _mode, target in redirects if target)
        for target in targets:
            if re.search(r"[\$`*?\[\]]", target):
                continue
            writes.append(("undeterminable", norm_path(target, cwd), None))


def posix_quotes(stmt):
    """Rewrite $'...' and substitution-free "..." as '...', so shlex reads them as
    bash does: shlex knows no $'...', and keeps the backslash in "\\$" and "\\`"."""
    out, i, n = [], 0, len(stmt)
    while i < n:
        c = stmt[i]
        if c == "\\":
            out.append(stmt[i:i + 2])
            i += 2
            continue
        if not (stmt.startswith("$'", i) or c in "'\""):
            out.append(c)
            i += 1
            continue
        end = quoted_end(stmt, i)
        if end < 0:
            out.append(stmt[i:])
            break
        seg, i = stmt[i:end], end
        kind, inner = quoted_piece(seg)
        if kind == "single" or (kind == "double" and live_substitution(inner)):
            out.append(seg)
            continue
        value = decode_ansi_c(inner) if kind == "ansi" else unescape_double(inner)
        out.append("'" + value.replace("'", "'\\''") + "'")
    return "".join(out)


def tokenize(stmt):
    lex = shlex.shlex(posix_quotes(stmt), posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    try:
        return list(lex)
    except ValueError:
        return []


def skip_globals(tokens, j, stop_words):
    """Walk past flags that sit before a subcommand word."""
    while j < len(tokens):
        t = tokens[j]
        if t in stop_words:
            return j
        if not t.startswith("-"):
            return None
        if t.startswith("--") and "=" in t:
            j += 1
            continue
        if not t.startswith("--") and len(t) > 2:
            j += 1
            continue
        j += 1
        if j < len(tokens) and not tokens[j].startswith("-") and tokens[j] not in stop_words:
            j += 1
    return j


def verb_index(tokens, i, cli):
    group, verbs = SUBCOMMANDS[cli]
    j = skip_globals(tokens, i + 1, {group})
    if j is None or j >= len(tokens) or tokens[j] != group:
        return None
    k = skip_globals(tokens, j + 1, verbs)
    if k is None or k >= len(tokens) or tokens[k] not in verbs:
        return None
    return k


def decode_ansi_c(text):
    """Decode a bash `$'...'` string. Unknown escapes keep the escaped character."""
    out, i, n = [], 0, len(text)
    simple = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"',
              "a": "\a", "b": "\b", "f": "\f", "v": "\v", "e": "\x1b", "E": "\x1b"}
    while i < n:
        if text[i] != "\\" or i + 1 >= n:
            out.append(text[i])
            i += 1
            continue
        nxt = text[i + 1]
        if nxt in simple:
            out.append(simple[nxt])
            i += 2
            continue
        if nxt in "01234567":
            j, octs = i + 1, ""
            while j < n and len(octs) < 3 and text[j] in "01234567":
                octs += text[j]
                j += 1
            out.append(chr(int(octs, 8) & 0xFF))
            i = j
            continue
        if nxt == "x":
            m = re.match(r"[0-9A-Fa-f]{1,2}", text[i + 2:])
            if m:
                out.append(chr(int(m.group(0), 16)))
                i += 2 + len(m.group(0))
                continue
        if nxt in "uU":
            width = 4 if nxt == "u" else 8
            hexd = text[i + 2:i + 2 + width]
            if re.fullmatch(r"[0-9A-Fa-f]{%d}" % width, hexd):
                out.append(chr(int(hexd, 16)))
                i += 2 + width
                continue
        out.append(nxt)
        i += 2
    return "".join(out)


def unescape_double(text):
    """Bash's backslash rules in "...". A backslash-newline pair is a line
    continuation, so both characters go."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i] == "\\" and i + 1 < n and text[i + 1] in "$`\"\\\n":
            if text[i + 1] != "\n":
                out.append(text[i + 1])
            i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def iter_shell_words(text):
    """Yield (kind, text) for each word. kind is bare, single, double, ansi, or op.
    Only a word that is one quoted string takes its kind. A word of several pieces
    (`--body='a b'`, `'can'\\''t'`) is bare, with its raw text."""
    i, n = 0, len(text)
    while i < n:
        while i < n and text[i] in " \t\n":
            i += 1
        if i >= n:
            return
        if text.startswith(("&&", "||"), i):
            yield "op", text[i:i + 2]
            i += 2
            continue
        if text[i] in "|&;<>":
            if text[i] in "<>" and i + 1 < n and text[i + 1] == text[i]:
                yield "op", text[i:i + 2]
                i += 2
            else:
                yield "op", text[i]
                i += 1
            continue
        j = word_end(text, i)
        yield classify_attached(text[i:j])
        i = j


def classify_attached(rest):
    return quoted_piece(rest) or ("bare", rest)


def attached_body(text, names):
    for n in names:
        if n.startswith("--") and text.startswith(n + "="):
            return classify_attached(text[len(n) + 1:])
        if (not n.startswith("--") and text.startswith(n) and len(text) > len(n)
                and not text.startswith("--")):
            return classify_attached(text[len(n):].lstrip("="))
    return None


def last_body_source(stmt, names):
    """Quote kind and raw text of the last body flag, or None."""
    last, words, i = None, list(iter_shell_words(stmt)), 0
    while i < len(words):
        kind, text = words[i]
        if kind == "bare" and text in names and i + 1 < len(words):
            last = words[i + 1]
            i += 2
            continue
        if kind == "bare":
            attached = attached_body(text, names)
            if attached:
                last = attached
        i += 1
    return last


def live_substitution(raw):
    """An unescaped `$(`, backtick, `${`, or `$name` in double-quoted text."""
    i, n = 0, len(raw)
    while i < n:
        if raw[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if raw[i] == "`" or raw.startswith("$(", i) or raw.startswith("${", i):
            return True
        if raw[i] == "$" and i + 1 < n and (raw[i + 1].isalnum() or raw[i + 1] == "_"):
            return True
        i += 1
    return False


def body_from_value(value, heredocs, stmt, names):
    """Literal text, a decoded `$'...'`, or a `$(cat <<EOF)` substitution.

    A single-quoted value and a decoded ANSI-C string are literal, even when
    they start with `$`, a backtick, or a code fence. In double quotes the
    substitution check sees the raw text, so a backslash keeps the next
    character literal, and the value is unescaped only after that check.
    """
    found = last_body_source(stmt, names)
    kind, text = found if found else ("unknown", value)
    if kind == "ansi":
        return decode_ansi_c(text)
    if kind == "single":
        return text
    if kind == "unknown":
        text = value
    m = re.match(r"\$\(\s*cat\s+<<-?\s*['\"]?\w+['\"]?[^\n]*\n__HEREDOC_(\d+)__\n", text)
    if m:
        return heredocs[int(m.group(1))][0]
    if kind == "double":
        if live_substitution(text):
            raise Undeterminable("body is a command substitution or variable")
        return unescape_double(text)
    if kind == "bare":
        return decode_word(text)
    if re.search(r"\$\(|`|\$\{|\$[A-Za-z_0-9]", text):
        raise Undeterminable("body is a command substitution or variable")
    return text


def stdin_file(stmt, piped):
    """The file a statement reads on stdin: `< file`, or `cat file |` before it."""
    tokens = tokenize(stmt)
    for k, t in enumerate(tokens[:-1]):
        if t == "<":
            return tokens[k + 1]
    if piped:
        words = tokenize(piped)
        files = [w for w in words[1:] if not w.startswith("-")]
        plain = not any(w.startswith("<") for w in words)
        if words and os.path.basename(words[0]) == "cat" and len(files) == 1 and plain:
            return files[0]
    return None


def body_from_file(path, heredocs, cwd, writes, stdin=None):
    if path == "-":
        if stdin:
            return body_from_file(stdin, heredocs, cwd, writes)
        if len(heredocs) == 1:
            return heredocs[0][0]
        raise Undeterminable("body comes from stdin, not a heredoc or a file")
    if path.startswith(("$", "`")) or re.search(r"[\$`]", path):
        raise Undeterminable("body file is a command substitution or variable")
    target = norm_path(path, cwd)
    state = None
    for mode, wpath, body in writes:
        if mode == "undeterminable":
            if wpath is None or wpath == target:
                state = "undet"
            continue
        if wpath != target:
            continue
        if mode == "append":
            if state == "undet":
                continue
            prev = state[1] if isinstance(state, tuple) else None
            if prev is None and os.path.isfile(target):
                with open(target, errors="replace") as fh:
                    prev = fh.read()
            state = ("write", (prev or "") + body)
        else:
            state = ("write", body)
    if isinstance(state, tuple):
        return state[1]
    if state == "undet":
        raise Undeterminable("body file may be rewritten in this command")
    if os.path.isfile(target):
        with open(target, errors="replace") as f:
            return f.read()
    raise Undeterminable("body file %s does not exist yet" % path)


def flag_value(tokens, i, names):
    """Return (value, tokens used) if tokens[i] is one of the flags."""
    t = tokens[i]
    for n in names:
        if t == n and i + 1 < len(tokens):
            return tokens[i + 1], 2
        if n.startswith("--") and t.startswith(n + "="):
            return t[len(n) + 1:], 1
        if not n.startswith("--") and t.startswith(n) and len(t) > 2:
            return t[2:].lstrip("="), 1
    return None, 0


def shell_bodies(command, cwd):
    """Yield (what, body or None) for each PR or MR command in a shell string."""
    text, heredocs = split_heredocs(command)
    writes = []
    for stmt, piped in split_statements(text, pipes=True):
        register_writes(stmt, cwd, heredocs, writes)
        register_plain_redirects(stmt, cwd, heredocs, writes)
        yield from statement_bodies(stmt, cwd, heredocs, writes, stdin_file(stmt, piped))
        tokens = tokenize(stmt)
        if tokens and tokens[0] == "cd" and len(tokens) > 1:
            nxt = tokens[1]
            cwd = nxt if os.path.isabs(os.path.expanduser(nxt)) else os.path.join(cwd, nxt)


SHELLS = {"bash", "sh", "dash", "zsh", "ksh"}


def c_script(tokens, i):
    """The script argument of `bash -c` / `sh -c`, including combined flags like `-xc`."""
    if os.path.basename(tokens[i]) not in SHELLS:
        return None
    j, take = i + 1, False
    while j < len(tokens):
        t = tokens[j]
        if t == "--":
            return tokens[j + 1] if take and j + 1 < len(tokens) else None
        if t.startswith("--"):
            j += 1
            continue
        if t.startswith("-") and t != "-":
            if "c" in t[1:]:
                take = True
            j += 1
            continue
        return t if take else None
    return None


def statement_bodies(stmt, cwd, heredocs, writes, stdin=None):
    tokens = tokenize(stmt)
    for i, tok in enumerate(tokens):
        cli = os.path.basename(tok)
        if cli not in SUBCOMMANDS:
            script = c_script(tokens, i)
            if script is not None:
                yield from shell_bodies(script, cwd)
            continue
        verb_i = verb_index(tokens, i, cli)
        if verb_i is None:
            continue
        creating = tokens[verb_i] in ("create", "new")
        group = SUBCOMMANDS[cli][0]
        what = "%s %s %s" % (cli, group, tokens[verb_i])
        flags, body, file_, fill, other = FLAGS[cli], None, None, False, False
        j = verb_i + 1
        while j < len(tokens):
            for key in ("body", "file"):
                v, used = flag_value(tokens, j, flags[key])
                if used:
                    if key == "body":
                        body, file_ = v, None
                    else:
                        file_, body = v, None
                    j += used - 1
                    break
            else:
                fill = fill or tokens[j] in flags["fill"]
                other = other or tokens[j] in flags["other"]
            j += 1
        try:
            if body is not None:
                yield what, body_from_value(body, heredocs, stmt, flags["body"])
            elif file_ is not None:
                yield what, body_from_file(file_, heredocs, cwd, writes, stdin)
            elif fill and (creating or cli == "glab"):
                yield what, ""  # --fill builds the body from commit messages
            elif creating:
                note("allowed %s: no body flag%s" % (what, ", editor or template" if other else ""))
        except Undeterminable as e:
            note("allowed %s: %s" % (what, e))


def prose_lines(body):
    """Yield (heading level or 0, heading text or line) for lines outside fenced
    code. A fence closes only on the same character, at least as long, with
    nothing after it."""
    fence = None
    for line in body.splitlines():
        marker = FENCE.match(line)
        if fence:
            m = marker and marker.group(1)
            if m and m[0] == fence[0] and len(m) >= len(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        hit = HEADING.match(line)
        if hit:
            yield len(hit.group(1)), re.sub(r"\s+#+\s*$", "", hit.group(2).strip()).strip()
        else:
            yield 0, line


def missing_headings(body):
    """H2 headings outside fenced code, matched in full and case-insensitively."""
    found = {text.casefold() for level, text in prose_lines(body) if level == 2}
    return [h for h in HEADINGS if h.casefold() not in found]


UNDO = ("easy to undo", "hard to undo", "can't undo")


def risk_answers_undo(body):
    """True when the visible text of the ## Risk section says one of UNDO. The
    section ends at the next H1 or H2. Fenced code and HTML comments don't count."""
    inside, text = False, []
    for level, line in prose_lines(body):
        if level in (1, 2):
            inside = level == 2 and line.casefold() == "risk"
        elif inside:
            text.append(line)
    visible = re.sub(r"<!--.*?(-->|$)", " ", "\n".join(text), flags=re.S)
    joined = " ".join(visible.split()).replace("\u2019", "'").casefold()
    return any(p in joined for p in UNDO)


def mcp_body(name, args):
    """Return (what, body or None), or None when the tool is not a PR tool."""
    low = name.lower()
    short = re.split(r"__|:", low)[-1]
    if short not in MCP_TOOLS:
        short = next((t for t in MCP_TOOLS if low.startswith("mcp_") and low.endswith("_" + t)), None)
    if not short:
        return None
    if isinstance(args, str):
        args = json.loads(args)
    if short == "save_merge_request":
        short = "update_merge_request" if "merge_request_iid" in args else "create_merge_request"
    value = next((args[k] for k in ("body", "description") if k in args), None)
    if value is None and short.startswith("update"):
        return None  # an update that leaves the body alone
    return short, value or ""


def check(data):
    """Return the names of the bodies that fail, as (what, missing headings)."""
    cwd = data.get("cwd") or os.getcwd()
    tc = data.get("toolCall")
    if isinstance(tc, dict):
        name, args = tc.get("name") or "", tc.get("args") or {}
        if name == "run_command" and isinstance(args, dict) and "CommandLine" in args:
            bodies = shell_bodies(args["CommandLine"], cwd)
        else:
            if name == "call_mcp_tool" and isinstance(args, dict):
                name, args = args.get("ToolName") or "", args.get("Arguments") or {}
            found = mcp_body(name, args)
            bodies = [found] if found else []
    else:
        name, args = data.get("tool_name") or "", data.get("tool_input") or {}
        if isinstance(args, dict) and "command" in args and not name.startswith(("mcp", "MCP")):
            bodies = shell_bodies(args["command"], cwd)
        elif data.get("command") and not name:  # Cursor beforeShellExecution
            bodies = shell_bodies(data["command"], cwd)
        else:
            found = mcp_body(name, args)
            bodies = [found] if found else []
    failures = []
    for what, body in bodies:
        if body is None:
            continue
        if re.search(r"__HEREDOC_\d+__", body):
            note("allowed %s: heredoc inside a shell -c string could not be read" % what)
            continue
        missing = missing_headings(body)
        if CONVERSATION_LINK.search(body):
            failures.append((what, "link"))
        elif missing:
            failures.append((what, missing))
        elif not risk_answers_undo(body):
            failures.append((what, "undo"))
    return failures


def main():
    data = json.load(sys.stdin)
    agy = isinstance(data.get("toolCall"), dict) or "hookEventName" in data
    cursor = ("cursor_version" in data or "workspace_roots" in data
              or (data.get("hook_event_name") or "P")[:1].islower()
              or ("command" in data and "tool_name" not in data))
    failures = [] if os.environ.get("PR_DESCRIPTION_HOOK") == "off" else check(data)
    if not failures:
        if agy:
            print(json.dumps({"decision": "allow"}))
        elif cursor:
            print(json.dumps({"permission": "allow"}))
        return 0
    what, missing = failures[0]
    if missing == "link":
        problem = ("It links to an agent conversation (a claude.ai session or project link, "
                   "a Claude-Session line, or an attribution comment). Delete it: PR text never "
                   "links to agent conversations.")
    elif missing == "undo":
        problem = ("The ## Risk section must answer \"Can we undo it?\" with Easy to undo, "
                   "Hard to undo, or Can't undo, then say why in one sentence.")
    else:
        problem = ("Missing headings: %s. Write the body with the H2 headings (## Why, "
                   "## Summary, ## Evidence, ## Risk), and keep any sections the repo "
                   "template requires." % (", ".join(missing) if missing != list(HEADINGS)
                                           else "all four"))
    msg = ("The body for `%s` does not follow the pr-description skill. %s Load the "
           "pr-description skill, fix the body, then run the command again. Do not set "
           "PR_DESCRIPTION_HOOK=off to get past this." % (what, problem))
    if agy:
        print(json.dumps({"decision": "deny", "reason": msg}))
        return 0
    if cursor:
        print(json.dumps({"permission": "deny", "user_message": msg, "agent_message": msg}))
        return 0
    sys.stderr.write(msg + "\n")
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # fail open: a broken hook must not stop the agent
        note("allowed, hook error: %s: %s" % (type(e).__name__, e))
        sys.exit(1)
