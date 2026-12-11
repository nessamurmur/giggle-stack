"""Fixture tests for giggle-stack/hooks/check-pr-body.py.

Run from the repo root: python3 -m unittest tests/test_check_pr_body.py -v
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(__file__), "..", "giggle-stack", "hooks", "check-pr-body.py")
GOOD = "## Why\nUsers can undo a save.\n\n## Summary\n```text\non(save)\n```\n\n## Evidence\nNot verified.\n\n## Risk\nEasy to undo. Revert.\n"
BAD = "## Summary\nIt's a \"fix\" for the save bug.\n"
CURSOR_EXTRA = {"cursor_version": "3.0", "workspace_roots": ["/tmp"], "conversation_id": "c"}


def run(payload, raw=None, env=None):
    full_env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
    full_env.update(env or {})
    p = subprocess.run([sys.executable, HOOK], input=raw if raw is not None else json.dumps(payload),
                       capture_output=True, text=True, env=full_env)
    return p.returncode, p.stdout, p.stderr


def claude(command, cwd="/tmp"):
    return {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": cwd,
            "tool_name": "Bash", "tool_input": {"command": command}}


def codex(command, cwd="/tmp"):
    return dict(claude(command, cwd), turn_id="t", tool_use_id="u", model="m")


def cursor_shell(command, cwd="/tmp"):
    return dict({"command": command, "cwd": cwd, "sandbox": False,
                 "hook_event_name": "beforeShellExecution"}, **CURSOR_EXTRA)


def cursor_pre(command, cwd="/tmp"):
    return dict({"hook_event_name": "preToolUse", "tool_name": "Shell", "cwd": cwd,
                 "tool_input": {"command": command, "working_directory": cwd}}, **CURSOR_EXTRA)


def agy_tool(name, args, cwd="/tmp"):
    return {"hookEventName": "PreToolUse", "cwd": cwd, "stepIdx": 1,
            "toolCall": {"id": "toolu_01", "name": name, "args": args}}


def antigravity(command, cwd="/tmp"):
    return agy_tool("run_command", {"CommandLine": command}, cwd)


class Base(unittest.TestCase):
    def blocked(self, payload, env=None):
        code, out, err = run(payload, env=env)
        if "toolCall" in payload or "hookEventName" in payload:
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(res["decision"], "deny")
            self.assertIn("pr-description", res["reason"])
        elif "cursor_version" in payload or payload.get("sandbox") is False:
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["permission"], "deny")
            self.assertIn("pr-description", json.loads(out)["agent_message"])
        else:
            self.assertEqual(code, 2, (out, err))
            self.assertIn("pr-description", err)

    def allowed(self, payload, env=None):
        code, out, err = run(payload, env=env)
        self.assertEqual(code, 0, err)
        if "toolCall" in payload or "hookEventName" in payload:
            self.assertEqual(json.loads(out)["decision"], "allow")
        elif "cursor_version" in payload or payload.get("sandbox") is False:
            self.assertEqual(json.loads(out)["permission"], "allow")
        return err

    def each(self, command, good):
        for make in (claude, codex, cursor_shell, cursor_pre, antigravity):
            (self.allowed if good else self.blocked)(make(command))


class Shell(Base):
    def test_body_flag(self):
        self.each("gh pr create --title t --body '%s'" % GOOD, True)
        self.each("gh pr create --title t --body 'No headings'", False)
        self.each('gh pr create -t t -b "x"', False)
        self.each("gh pr create --body='%s'" % GOOD.replace("'", ""), True)

    def test_body_file(self):
        d = tempfile.mkdtemp()
        for name, text in (("good.md", GOOD), ("bad.md", BAD)):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        self.each("gh pr create -t t --body-file %s/good.md" % d, True)
        self.each("gh pr create -t t -F %s/bad.md" % d, False)
        self.allowed(claude("gh pr create -t t -F good.md", cwd=d))
        self.allowed(claude("cd %s && gh pr create -t t -F good.md" % d))
        self.blocked(claude("glab mr create -t t --description-file bad.md", cwd=d))

    def test_heredoc_in_substitution(self):
        fmt = "gh pr create --title t --body \"$(cat <<'EOF'\n%s\nEOF\n)\""
        self.each(fmt % GOOD, True)
        self.each(fmt % BAD, False)  # the body has an apostrophe and double quotes
        self.each(fmt.replace("'EOF'", "EOF") % GOOD, True)

    def test_stdin(self):
        self.each("gh pr create -t t -F - <<'EOF'\n%s\nEOF" % GOOD, True)
        self.each("gh pr create -t t --body-file - <<'EOF'\n%s\nEOF" % BAD, False)
        self.each("cat <<'EOF' | gh pr create -t t -F -\n%s\nEOF" % GOOD, True)
        self.each("cat <<'EOF' | gh pr create -t t -F -\n%s\nEOF" % BAD, False)

    def test_stdin_from_file(self):
        d = tempfile.mkdtemp()
        for name, text in (("good.md", GOOD), ("bad.md", BAD)):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        for shape in ("cat {d}/{f} | gh pr create -t t -F -", "cat {d}/{f} |& gh pr create -t t -F -",
                      "gh pr create -t t --body-file - < {d}/{f}", "gh pr create -t t -F - <{d}/{f}",
                      "glab mr create -t t --description-file - < {d}/{f}",
                      "cat {d}/{f} |\n  gh pr create -t t -F -", "cat {d}/{f} |&\n  gh pr create -t t -F -"):
            with self.subTest(shape=shape):
                self.each(shape.format(d=d, f="good.md"), True)
                self.each(shape.format(d=d, f="bad.md"), False)
        # A file read in an earlier statement, not piped, still can't be seen.
        self.allowed(claude("cat %s/bad.md; gh pr create -t t -F -" % d))

    def test_file_written_in_same_command(self):
        cmd = "cat > /tmp/nope-%d.md <<'EOF'\n%s\nEOF\ngh pr create -t t -F /tmp/nope-%d.md"
        pid = os.getpid()
        self.each(cmd % (pid, GOOD, pid), True)
        self.each(cmd % (pid, BAD, pid), False)

    def test_glab(self):
        self.each("glab mr create -t t --description '%s'" % GOOD, True)
        self.each("glab mr create -t t -d 'plain'", False)
        self.each("glab mr update 3 --description 'plain'", False)
        self.each("glab mr update 3 --ready", True)

    def test_edit_and_other_commands(self):
        self.each("gh pr edit 3 --body 'plain'", False)
        self.each("gh pr edit 3 --add-label bug", True)
        self.each("gh pr view 3 --json body", True)
        self.each("gh pr comment 3 --body 'plain'", True)
        self.each("git commit -m 'gh pr create --body x'", True)
        self.each("/usr/local/bin/gh pr create -t t -b plain", False)

    def test_fill_and_web(self):
        self.each("gh pr create --fill", False)
        self.each("gh pr create --fill --body '%s'" % GOOD, True)
        self.each("gh pr create --web", True)
        self.each("glab mr create --fill --yes", False)

    def test_chains(self):
        self.each("git push -u origin x && gh pr create -t t -b '%s'" % GOOD, True)
        self.each("git push && gh pr create -t t -b '%s' && gh pr edit 2 -b plain" % GOOD, False)
        self.each("bash -c 'gh pr create -t t -b plain'", False)

    def test_undeterminable_is_allowed_and_logged(self):
        log = os.path.join(tempfile.mkdtemp(), "hook.log")
        env = {"PR_DESCRIPTION_HOOK_LOG": log}
        for cmd in ('gh pr create -t t --body "$(cat body.md)"', 'gh pr create -t t --body "$BODY"',
                    "gh pr create -t t -F <(echo hi)", "gh pr create -t t -F /nonexistent/body.md",
                    "echo hi | gh pr create -t t -F -"):
            err = self.allowed(claude(cmd), env=env)
            self.assertIn("allowed", err, cmd)
        with open(log) as f:
            self.assertGreaterEqual(len(f.read().splitlines()), 5)

    def test_off_switch(self):
        self.allowed(claude("gh pr create -t t -b plain"), env={"PR_DESCRIPTION_HOOK": "off"})

    def test_parent_off_switch_does_not_leak(self):
        old = os.environ.get("PR_DESCRIPTION_HOOK")
        os.environ["PR_DESCRIPTION_HOOK"] = "off"
        try:
            self.blocked(claude("gh pr create -t t -b plain"))
        finally:
            if old is None:
                os.environ.pop("PR_DESCRIPTION_HOOK", None)
            else:
                os.environ["PR_DESCRIPTION_HOOK"] = old

    def test_global_repo_flag(self):
        self.each("gh -R owner/repo pr create --body 'plain'", False)
        self.each("gh --repo owner/repo pr create --title t --body '%s'" % GOOD, True)
        self.each("gh --repo=owner/repo pr edit 3 --body 'plain'", False)
        self.each("gh pr -R owner/repo create -b plain", False)
        self.each("glab -R group/proj mr create -d 'plain'", False)
        self.each("gh --hostname github.com pr create -b plain", False)

    def test_same_command_write_beats_stale_file(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "body.md")
        with open(path, "w") as f:
            f.write(BAD)
        self.each("cat > %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, GOOD, path), True)
        with open(path, "w") as f:
            f.write(GOOD)
        self.each("cat > %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, BAD, path), False)
        log = os.path.join(d, "hook.log")
        err = self.allowed(claude('cat > "$OUT" <<\'EOF\'\n%s\nEOF\ngh pr create -t t -F %s' % (GOOD, path)),
                           env={"PR_DESCRIPTION_HOOK_LOG": log})
        self.assertIn("allowed", err)

    def test_later_command_flag_is_not_the_body(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "good.md")
        with open(path, "w") as f:
            f.write(GOOD)
        self.each("gh pr create --body-file %s\ngit switch -b next-feature" % path, True)
        self.each("gh pr create -t t -b '%s'; git switch -b next" % GOOD, True)
        self.each("gh pr create -t t -b plain\ngit status", False)
        self.each("gh pr create \\\n  -t t -b plain", False)

    def test_fenced_and_inexact_headings(self):
        fenced = "## Summary\n\n```markdown\n## Why\n\n## Evidence\n\n## Risk\n```\n"
        self.each("gh pr create --body '%s'" % fenced, False)
        prefix = "## Why\n\n## Summary\n\n## Evidence\n\n## Risk factors\nStill missing Risk.\n"
        self.each("gh pr create --body '%s'" % prefix, False)
        folded = "## why\n\n## Summary\n\n## Evidence\n\n## Risk\nEasy to undo.\n"
        self.each("gh pr create --body '%s'" % folded, True)

    def test_glab_update_fill(self):
        self.each("glab mr update 3 --fill --yes", False)
        self.each("glab mr update 3 --fill-description --yes", False)
        self.each("glab mr update 3 --fill-title --yes", True)
        self.each("glab mr update 3 --fill --description '%s'" % GOOD, True)


class Undo(Base):
    """## Risk must answer "Can we undo it?" with one of three phrases."""

    HEAD = "## Why\nw\n\n## Summary\ns\n\n## Evidence\ne\n\n"

    def test_phrases(self):
        for risk in ("Easy to undo. Revert it.", "**Can we undo it?** Hard to undo. Backfill.",
                     "Can't undo. The column is dropped.", "Can\u2019t undo. Dropped.",
                     "### Rollback\neasy to undo.",
                     "- Revert the commit. Easy\n  to undo.",
                     "<!-- pick one --> Hard to undo. Backfill."):
            with self.subTest(risk):
                self.each("gh pr create -t t -F - <<'EOF'\n%s## Risk\n%s\nEOF" % (self.HEAD, risk), True)

    def test_no_answer(self):
        for body in (self.HEAD + "## Risk\nLow risk.\n",
                     self.HEAD + "## Risk\n",
                     "## Why\nEasy to undo.\n\n## Summary\ns\n\n## Evidence\ne\n\n## Risk\nLow.\n",
                     self.HEAD + "## Risk\nLow.\n\n## Notes\nEasy to undo.\n",
                     self.HEAD + "## Risk\n```text\nEasy to undo.\n```\n",
                     self.HEAD + "## Risk\nLow.\n\n# Appendix\nThe docs change was easy to undo.\n",
                     self.HEAD + "## Risk\n<!-- Easy to undo, Hard to undo, or Can't undo? -->\nLow.\n",
                     self.HEAD + "## Risk\n<!--\nEasy to undo\n-->\nLow.\n",
                     self.HEAD + "## Risk\n````markdown\n```\nEasy to undo.\n```\n````\n"):
            with self.subTest(body):
                self.each("gh pr create -t t -F - <<'EOF'\n%sEOF" % body, False)
        code, _, err = run(claude("gh pr create -t t -b '%s## Risk\nLow.\n'" % self.HEAD))
        self.assertEqual(code, 2)
        self.assertIn("Can we undo it?", err)


class ConversationLinks(Base):
    # Built by concatenation so this file holds no link that the public-text check flags.
    SITE = "https://claude" + ".ai/"
    LINKS = (SITE + "code/session_01abc", SITE + "code/project/chan_1?thread=x",
             SITE + "chat/abc", "Claude-" + "Session: https://example.com/s",
             "<!-- claude-projects-" + "attribution: {} -->")

    def test_blocks_conversation_links(self):
        for link in self.LINKS:
            with self.subTest(link=link):
                body = GOOD + "\n" + link + "\n"
                self.each("gh pr create -t t -F - <<'EOF'\n%s\nEOF" % body, False)
                self.blocked(dict(claude(""), tool_name="mcp__github__create_pull_request",
                                  tool_input={"title": "t", "body": body}))

    def test_names_the_problem(self):
        body = GOOD + "\n" + self.LINKS[0] + "\n"
        _, _, err = run(claude("gh pr create -t t -F - <<'EOF'\n%s\nEOF" % body))
        self.assertIn("agent conversation", err)

    def test_allows_product_links(self):
        for link in ("Generated by [Claude Code](" + self.SITE + "code)",
                     "https://claude.com/claude-code"):
            with self.subTest(link=link):
                body = GOOD + "\n" + link + "\n"
                self.each("gh pr create -t t -F - <<'EOF'\n%s\nEOF" % body, True)


class CursorDocShape(Base):
    def test_bare_before_shell_execution_payload(self):
        """The payload exactly as the Cursor docs list it, with no common fields."""
        self.blocked({"command": "gh pr create -t t -b plain", "cwd": "/tmp", "sandbox": False})
        self.allowed({"command": "git status", "cwd": "/tmp", "sandbox": False})


class Mcp(Base):
    def call(self, harness, tool, args):
        if harness == "claude":
            return dict(claude(""), tool_name="mcp__github__" + tool, tool_input=args)
        if harness == "codex":
            return dict(codex(""), tool_name="mcp__plugin_g_github__" + tool, tool_input=args)
        if harness == "cursor_pre":
            return dict(cursor_pre(""), tool_name="MCP:" + tool, tool_input=args)
        if harness == "antigravity":
            return agy_tool("mcp_github_" + tool, args)
        if harness == "antigravity_lazy":
            return agy_tool("call_mcp_tool", {"ServerName": "github", "ToolName": tool, "Arguments": args})
        return dict({"hook_event_name": "beforeMCPExecution", "tool_name": tool, "mcp_server_name": "github",
                     "tool_input": json.dumps(args)}, **CURSOR_EXTRA)

    def each(self, tool, args, good):
        for h in ("claude", "codex", "cursor_pre", "cursor_mcp", "antigravity", "antigravity_lazy"):
            (self.allowed if good else self.blocked)(self.call(h, tool, args))

    def test_create(self):
        self.each("create_pull_request", {"title": "t", "body": GOOD}, True)
        self.each("create_pull_request", {"title": "t", "body": BAD}, False)
        self.each("create_pull_request", {"title": "t"}, False)
        self.each("create_merge_request", {"title": "t", "description": BAD}, False)
        self.each("create_merge_request", {"title": "t", "description": GOOD}, True)

    def test_update(self):
        self.each("update_pull_request", {"pull_number": 1, "state": "closed"}, True)
        self.each("update_pull_request", {"pull_number": 1, "body": BAD}, False)

    def test_gitlab_save_merge_request(self):
        """GitLab's save_merge_request creates without merge_request_iid and updates with it."""
        self.each("save_merge_request", {"project_id": "g/p", "title": "t", "description": BAD}, False)
        self.each("save_merge_request", {"project_id": "g/p", "title": "t"}, False)
        self.each("save_merge_request", {"project_id": "g/p", "title": "t", "description": GOOD}, True)
        self.each("save_merge_request", {"project_id": "g/p", "merge_request_iid": 4, "description": BAD}, False)
        self.each("save_merge_request", {"project_id": "g/p", "merge_request_iid": 4, "add_labels": ["bug"]}, True)
        self.each("save_merge_request_review", {"method": "create_note", "body": "LGTM"}, True)

    def test_other_tools(self):
        self.each("create_pull_request_review", {"body": "LGTM"}, True)
        self.each("list_pull_requests", {}, True)
        self.allowed(self.call("antigravity_lazy", "run_sql", {"command": "gh pr create -b bad"}))


class Matchers(unittest.TestCase):
    def test_cursor_matcher_sees_global_flags(self):
        repo = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(repo, "giggle-stack", "hooks", "cursor.json")) as fh:
            cursor = json.load(fh)
        pat = cursor["hooks"]["beforeShellExecution"][0]["matcher"]
        with open(os.path.join(repo, "README.md")) as fh:
            readme = fh.read()
        block = re.search(r"```json\n(\{.*?\n\})\n```", readme, re.S).group(1)
        readme_pat = json.loads(block)["hooks"]["beforeShellExecution"][0]["matcher"]
        self.assertEqual(pat, readme_pat)
        rx = re.compile(pat)
        for sample in ("gh -R owner/repo pr create --body x",
                       "gh --repo owner/repo pr edit 1 --body x",
                       "gh --repo=owner/repo pr create -b x",
                       "glab -R group/proj mr update 3 --fill",
                       "gh pr create --body x"):
            self.assertRegex(sample, rx, sample)

    def test_antigravity_matcher(self):
        repo = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(repo, "giggle-stack", "hooks.json")) as fh:
            agy_hooks = json.load(fh)
        pat = agy_hooks["pr-description"]["PreToolUse"][0]["matcher"]
        rx = re.compile(pat)
        for sample in ("run_command", "call_mcp_tool", "mcp_github_create_pull_request", "mcp__gitlab__update_merge_request"):
            self.assertRegex(sample, rx, sample)
        for skip in ("read_file", "edit_file"):
            self.assertNotRegex(skip, rx, skip)


PHRASE = "H2 headings (## Why, ## Summary, ## Evidence, ## Risk)"


class CommandShapes(Base):
    """Command shapes the hook has to read: heredoc, redirect, tee, $'..', -R,
    bash -c, and newline-separated commands. A row is (name, seed, command,
    allow, note). seed is written to the body file before the command, or None.
    note is 'forbid' when an allow must not be a fail-open, or 'require' when
    the body really cannot be read."""

    def test_matrix(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "body.md")
        fresh = os.path.join(d, "fresh.md")
        partial = "## Why\nw\n\n## Summary\ns\n"
        rest = "## Evidence\ne\n\n## Risk\nHard to undo. r\n"
        fence_in = "```markdown\n## Why\n\n## Summary\n\n## Evidence\n\n## Risk\n```\n"
        fence_out = "```\nnote\n```\n" + GOOD
        ansi_good = "gh pr create --title t -b $'%s'" % GOOD.replace("\n", "\\n")
        rows = [
            ("heredoc", None,
             "gh pr create --title t --body \"$(cat <<'EOF'\n%s\nEOF\n)\"" % GOOD,
             True, "forbid"),
            ("redirect before heredoc", BAD,
             "cat > %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, GOOD, path),
             True, "forbid"),
            ("redirect after heredoc, good rewrite", BAD,
             "cat <<'EOF' > %s\n%s\nEOF\ngh pr create -t t -F %s" % (path, GOOD, path),
             True, "forbid"),
            ("redirect after heredoc, bad rewrite", GOOD,
             "cat <<'EOF' > %s\n%s\nEOF\ngh pr create -t t -F %s" % (path, BAD, path),
             False, None),
            ("tee heredoc, good rewrite", BAD,
             "tee %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, GOOD, path),
             True, "forbid"),
            ("tee heredoc, bad rewrite", GOOD,
             "tee %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, BAD, path),
             False, None),
            ("tee then devnull", BAD,
             "tee %s >/dev/null <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, GOOD, path),
             True, "forbid"),
            ("pipe to tee", BAD,
             "cat <<'EOF' | tee %s >/dev/null\n%s\nEOF\ngh pr create -t t -F %s" % (path, GOOD, path),
             True, "forbid"),
            ("tee -a completes the file", partial,
             "tee -a %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (path, rest, path),
             True, "forbid"),
            ("tee -a creates a bad file", None,
             "tee -a %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s" % (fresh, BAD, fresh),
             False, None),
            ("ansi-c bad body", None,
             "gh pr create --title t -b $'## Summary\\ns\\n'",
             False, None),
            ("ansi-c good body", None, ansi_good, True, "forbid"),
            ("literal backtick body", None,
             "gh pr create --title t -b '`bootstrap.sh` now clones giggle-stack.'",
             False, None),
            ("literal dollar body", None,
             "gh pr create --title t -b '$5 saved per run.'",
             False, None),
            ("leading fence without headings", None,
             "gh pr create --body '%s'" % fence_in, False, None),
            ("leading fence with h2 outside", None,
             "gh pr create --body '%s'" % fence_out, True, "forbid"),
            ("unexpanded variable", None,
             'gh pr create --title t --body "$BODY"', True, "require"),
            ("unexpanded command substitution", None,
             'gh pr create --title t -b "$(cat body.md)"', True, "require"),
            ("bash -c with -R", None,
             "bash -c 'gh -R o/r pr create --title t -b plain'", False, None),
            ("bash -lc with --repo", None,
             "bash -lc 'cd /tmp && gh --repo o/r pr edit 1 -b plain'", False, None),
            ("bash -xc", None,
             "bash -xc 'gh pr create -b plain'", False, None),
            ("bash -ec with --repo=", None,
             "bash -ec 'gh --repo=o/r pr create -b plain'", False, None),
            ("sh -c with -R", None,
             "sh -c 'gh -R o/r pr create -b plain'", False, None),
            ("newline-separated commands", None,
             "echo setup\ngh pr create -t t -b '%s'\ngit status" % GOOD, True, "forbid"),
        ]
        for name, seed, command, allow, note in rows:
            with self.subTest(name):
                if seed is None:
                    if os.path.exists(path):
                        os.remove(path)
                else:
                    with open(path, "w") as fh:
                        fh.write(seed)
                self.each(command, allow)
                if note:
                    err = self.allowed(claude(command)) if allow else ""
                    if note == "forbid":
                        self.assertNotIn("allowed", err)
                    else:
                        self.assertIn("allowed", err)
                        self.assertIn("command substitution", err)

    def test_escaped_double_quotes_are_checked(self):
        """A backslash before ` or $ in double quotes is literal text."""
        bad_tick = 'gh pr create -t t -b "## Summary\nFixed \\`x\\` clone."'
        bad_dollar = 'gh pr create -t t -b "## Summary\nSaves \\$5 per run."'
        glab = 'glab mr create -t t -d "## Summary\nFixed \\`x\\`."'
        escaped_good = 'gh pr create -t t -b "%s"' % GOOD.replace("`", "\\`")
        live = 'gh pr create -t t -b "## Summary\nCosts $1 each"'
        self.each(bad_tick, False)
        self.each(bad_dollar, False)
        self.each(glab, False)
        err = self.allowed(claude(escaped_good))
        self.assertNotIn("allowed", err)
        err = self.allowed(claude(live))
        self.assertIn("allowed", err)
        self.assertIn("command substitution", err)

    def test_printf_or_echo_redirect_fails_open(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "body.md")
        with open(path, "w") as fh:
            fh.write(BAD)
        cmd = "printf '%%s' '%s' > %s\ngh pr create -t t -F %s" % (GOOD, path, path)
        err = self.allowed(claude(cmd))
        self.assertIn("allowed", err)
        with open(path, "w") as fh:
            fh.write(GOOD)
        cmd = "echo '## Summary' > %s\ngh pr create -t t --body-file %s" % (path, path)
        err = self.allowed(claude(cmd))
        self.assertIn("allowed", err)

    def test_heredoc_inside_bash_c_fails_open(self):
        stdin = "bash -c \"gh pr create --title t -F - <<'EOF'\n%s\nEOF\n\"" % GOOD
        err = self.allowed(claude(stdin))
        self.assertIn("allowed", err)
        quoted = "bash -c 'gh pr create --title t -F - <<EOF\n%s\nEOF\n'" % GOOD
        err = self.allowed(claude(quoted))
        self.assertIn("allowed", err)
        d = tempfile.mkdtemp()
        path = os.path.join(d, "body.md")
        written = "bash -c \"cat > %s <<'EOF'\n%s\nEOF\ngh pr create -t t -F %s\"" % (path, BAD, path)
        err = self.allowed(claude(written))
        self.assertIn("allowed", err)
        wrapped = "bash -c \"gh pr create -b \\\"\\$(cat <<'EOF'\n%s\nEOF\n)\\\"\"" % GOOD
        err = self.allowed(claude(wrapped))
        self.assertIn("allowed", err)

    def test_heredoc_append_is_the_body(self):
        """cat >> F <<EOF writes the heredoc, for gh and glab."""
        d = tempfile.mkdtemp()
        missing = os.path.join(d, "missing.md")
        stale = os.path.join(d, "stale.md")
        body = "## Summary\ns\n"
        with open(stale, "w") as fh:
            fh.write(BAD)
        commands = []
        for path in (missing, stale):
            commands.append("cat >> %s <<'EOF'\n%s\nEOF\ngh pr create --title t --body-file %s" % (path, body, path))
            commands.append("cat >> %s <<'EOF'\n%s\nEOF\nglab mr create --title t --description-file %s" % (path, body, path))
        for command in commands:
            self.each(command, False)

    def test_other_redirect_does_not_disable_the_check(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "body.md")
        with open(path, "w") as fh:
            fh.write(BAD)
        self.each("gh pr create --title t --body-file %s > $LOG" % path, False)
        self.each("echo hi > $LOG\ngh pr create --title t --body-file %s" % path, False)
        self.each("glab mr create --title t --description-file %s > $LOG" % path, False)

    def test_plain_write_to_the_body_file_fails_open(self):
        d = tempfile.mkdtemp()
        path = os.path.join(d, "body.md")
        forms = (
            "printf '%%s' '%s' > %s",
            "printf '%%s' '%s' 1> %s",
            "printf '%%s' '%s' | tee %s >/dev/null",
            "printf '%%s' '%s' | tee -a %s",
        )
        readers = (
            "gh pr create --title t --body-file %s" % path,
            "glab mr create --title t --description-file %s" % path,
        )
        for form in forms:
            for reader in readers:
                with open(path, "w") as fh:
                    fh.write(BAD)
                command = form % (GOOD, path) + "\n" + reader
                with self.subTest(command=command[:40]):
                    err = self.allowed(claude(command))
                    self.assertIn("allowed", err)
                with open(path, "w") as fh:
                    fh.write(GOOD)
                command = form % ("## Summary\ns\n", path) + "\n" + reader
                with self.subTest(command="bad " + command[:32]):
                    err = self.allowed(claude(command))
                    self.assertIn("allowed", err)

    def test_deny_message_names_h2(self):
        _, _, err = run(claude("gh pr create -t t -b plain"))
        self.assertIn(PHRASE, err)

    def test_docs_name_h2(self):
        repo = os.path.join(os.path.dirname(__file__), "..")
        for rel in ("README.md",):
            with open(os.path.join(repo, rel)) as fh:
                self.assertIn(PHRASE, fh.read(), rel)


def sq(s):
    """Single-quote s the way agents do, writing each ' as '\\''."""
    return "'" + s.replace("'", "'\\''") + "'"


def dq(s):
    return '"' + "".join("\\" + c if c in '\\"$`' else c for c in s) + '"'


def ansi(s):
    return "$'" + "".join({"\\": "\\\\", "'": "\\'", "\n": "\\n"}.get(c, c) for c in s) + "'"


class EscapedQuotes(Base):
    """A backslash-escaped quote is part of the word around it, and a bash -c "..."
    script is unescaped before it is read. Each allow here must not be a fail-open."""

    APOS = GOOD.replace("Users can undo", "Users can't lose")
    FENCED = "```\n## Why\n## Summary\n## Evidence\n## Risk\nEasy to undo.\n```\n"

    def check(self, command, allow):
        self.each(command, allow)
        if allow:
            self.assertNotIn("allowed", self.allowed(claude(command)))

    def test_apostrophe_in_single_quotes(self):
        self.check("gh pr create -t t --body " + sq(self.APOS), True)
        self.check("gh pr create -t t --body=" + sq(self.APOS), True)
        self.check("gh pr create -t t --body " + sq("It's fixed."), False)
        self.check("gh pr create -t t --body " + sq("Can't undo.\n## Why"), False)
        self.check("gh pr create -t t --body=" + sq("Can't undo.\n## Why"), False)

    def test_escaped_quote_in_ansi_c(self):
        self.check("gh pr create -t t --body=" + ansi("Can't undo."), False)
        self.check("gh pr create -t t -b " + ansi("Can't undo.\n## Why"), False)
        self.check("gh pr create -t t -b " + ansi(self.APOS), True)

    def test_apostrophe_idiom_around_bash_c(self):
        self.check("bash -c " + sq("gh pr create -t t -b " + sq("## Why\n## Why")), False)
        self.check("bash -c " + sq("gh pr create -t t -b " + sq(self.APOS)), True)

    def test_double_quoted_bash_c_is_unescaped(self):
        self.check("bash -c " + dq("gh pr create -t t --body=" + ansi(GOOD)), True)
        self.check("bash -c " + dq("gh pr create -t t --body " + ansi("## Why")), False)
        self.check("bash -c " + dq("gh pr create -t t --body " + sq(self.FENCED)), False)
        self.check("bash -c " + dq("gh pr create -t t -b " + dq("```")), False)
        self.check("bash -c " + dq("gh pr create -t t -b " + dq(GOOD)), True)

    def test_continuation_in_double_quotes(self):
        """In "...", bash drops a backslash-newline pair, so the next line goes on."""
        self.check('bash -c "gh pr create --title T \\\n--body plain"', False)
        self.check('bash -c "gh pr create --title T \\\n--body %s"' % sq(GOOD), True)
        self.check('gh pr create -t t -b "## Summary\\\ns"', False)


class Failures(Base):
    def test_bad_input_fails_open(self):
        for raw in ("", "not json", "[1,2]"):
            code, _, err = run(None, raw=raw)
            self.assertNotEqual(code, 2)
            self.assertIn("allowed", err)

    def test_unknown_shape_is_allowed(self):
        self.allowed({"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "x"}})
        self.allowed({})


if __name__ == "__main__":
    unittest.main()
