#!/usr/bin/env python3
"""Run deterministic Giggle Stack verification checks and retain their evidence."""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PLUGIN = ROOT / "giggle-stack"
HOOK = PLUGIN / "hooks" / "check-pr-body.py"
GOOD = "## Why\nUsers can undo a save.\n\n## Summary\nSave the value.\n\n## Evidence\nThe saved value appears.\n\n## Risk\nEasy to undo. Revert the change.\n"
BAD = "## Why\nUsers can undo a save.\n\n## Summary\nSave the value.\n\n## Risk\nEasy to undo. Revert the change.\n"
EXTRA = {"cursor_version": "3.0", "workspace_roots": ["/tmp"], "conversation_id": "verify"}


def run(command, *, payload=None, cwd=ROOT, env=None):
    return subprocess.run(command, input=json.dumps(payload) if payload is not None else None,
                          text=True, capture_output=True, cwd=cwd, env=env)


def claude_payload(command="", tool="Bash", tool_input=None):
    return {"hook_event_name": "PreToolUse", "session_id": "verify", "cwd": "/tmp",
            "tool_name": tool, "tool_input": tool_input if tool_input is not None else {"command": command}}


def cursor_shell_payload(command):
    return {"command": command, "cwd": "/tmp", "sandbox": False,
            "hook_event_name": "beforeShellExecution", **EXTRA}


def cursor_mcp_payload(body):
    return {"hook_event_name": "beforeMCPExecution", "tool_name": "create_pull_request",
            "mcp_server_name": "github", "tool_input": json.dumps({"title": "verify", "body": body}), **EXTRA}


def cases():
    return [
        ("gh pr create", "gh pr create --title verify --body '{BODY}'"),
        ("gh pr edit", "gh pr edit 1 --body '{BODY}'"),
        ("glab mr create", "glab mr create --title verify --description '{BODY}'"),
        ("MCP pull request", None),
    ]


def hook_checks():
    results = []
    hook_config = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
    cursor_config = json.loads((PLUGIN / "hooks" / "cursor.json").read_text())
    hook_command = hook_config["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    hook_command = hook_command.replace('${CLAUDE_PLUGIN_ROOT}', str(PLUGIN))
    cursor_shell = cursor_config["hooks"]["beforeShellExecution"][0]
    cursor_mcp = cursor_config["hooks"]["preToolUse"][0]
    hook_argv = shlex.split(hook_command)
    cursor_shell_argv = shlex.split(cursor_shell["command"])
    cursor_mcp_argv = shlex.split(cursor_mcp["command"])
    matcher = re.compile(cursor_shell["matcher"])

    for config_name, argv, cwd, kind in (
        ("hooks.json", hook_argv, ROOT, "claude"),
        ("cursor.json shell", cursor_shell_argv, PLUGIN, "cursor-shell"),
    ):
        for label, shell_command in cases():
            if kind == "cursor-shell" and shell_command and not matcher.search(shell_command):
                results.append((f"hook / {config_name} / {label} / matcher", False, "Configured matcher did not match"))
                continue
            for body_kind, body in (("good body", GOOD), ("bad body", BAD)):
                cmd = shell_command.replace("{BODY}", body) if shell_command else ""
                if label == "MCP pull request":
                    if kind == "claude":
                        payload = claude_payload(tool="mcp__github__create_pull_request",
                                                 tool_input={"title": "verify", "body": body})
                        this_argv, this_cwd = argv, cwd
                        proc = run(this_argv, payload=payload, cwd=this_cwd)
                        ok = proc.returncode == (0 if body_kind == "good body" else 2)
                        if body_kind == "bad body":
                            ok = ok and "pr-description" in proc.stderr
                        results.append((f"hook / {config_name} / {label} / {body_kind}", ok,
                                        f"exit={proc.returncode}; stdout={proc.stdout.strip()!r}; stderr={proc.stderr.strip()!r}"))
                    else:
                        proc = run(cursor_mcp_argv, payload=cursor_mcp_payload(body), cwd=PLUGIN)
                        try:
                            response = json.loads(proc.stdout)
                            ok = proc.returncode == 0 and response.get("permission") == ("allow" if body_kind == "good body" else "deny")
                            if body_kind == "bad body":
                                ok = ok and "pr-description" in response.get("agent_message", "")
                        except (json.JSONDecodeError, AttributeError):
                            ok = False
                        results.append((f"hook / cursor.json MCP / {label} / {body_kind}", ok,
                                        f"exit={proc.returncode}; stdout={proc.stdout.strip()!r}; stderr={proc.stderr.strip()!r}"))
                    continue
                if kind == "claude":
                    payload = claude_payload(cmd)
                    proc = run(argv, payload=payload, cwd=cwd)
                    expected = 0 if body_kind == "good body" else 2
                    ok = proc.returncode == expected and (body_kind != "bad body" or "pr-description" in proc.stderr)
                else:
                    payload = cursor_shell_payload(cmd)
                    proc = run(cursor_shell_argv, payload=payload, cwd=PLUGIN)
                    try:
                        response = json.loads(proc.stdout)
                        expected = "allow" if body_kind == "good body" else "deny"
                        ok = proc.returncode == 0 and response.get("permission") == expected
                        if body_kind == "bad body":
                            ok = ok and "pr-description" in response.get("agent_message", "")
                    except (json.JSONDecodeError, AttributeError):
                        ok = False
                results.append((f"hook / {config_name} / {label} / {body_kind}", ok,
                                f"exit={proc.returncode}; stdout={proc.stdout.strip()!r}; stderr={proc.stderr.strip()!r}"))
    return results


def command_checks():
    results = []
    env = dict(os.environ)
    env["BASE_REF"] = "origin/main"
    ready = run([sys.executable, "-m", "unittest", "tests/test_repo_rules.py", "tests/test_check_pr_body.py"], env=env)
    results.append(("repo rules / Ready-to-merge command", ready.returncode == 0,
                    f"exit={ready.returncode}\n{ready.stdout}{ready.stderr}"))
    if ready.returncode:
        version = run([sys.executable, "-m", "unittest",
                       "tests.test_repo_rules.Manifests.test_version_bumped_when_plugin_changes"], env=env)
        results.append(("repo rules / version check", version.returncode == 0,
                        f"exit={version.returncode}\n{version.stdout}{version.stderr}"))

    for probe in ("probe_t1.py", "regress_t1.py", "probe_t2.py", "regress_t2.py"):
        env["HOOK"] = str(HOOK)
        env["REPO"] = str(ROOT)
        proc = run([sys.executable, f"evals/ablation-2026-12/{probe}"], env=env)
        results.append((f"ablation replay / {probe}", proc.returncode == 0,
                        f"exit={proc.returncode}\n{proc.stdout}{proc.stderr}"))
    return results


def main():
    evidence = Path(tempfile.mkdtemp(prefix="verify-giggle-stack-evidence-"))
    scratch = tempfile.mkdtemp(prefix="verify-giggle-stack-payloads-")
    all_results = []
    try:
        all_results.extend(hook_checks())
        all_results.extend(command_checks())
    except Exception as exc:
        all_results.append(("verification runner", False, f"{type(exc).__name__}: {exc}"))
    finally:
        import shutil
        shutil.rmtree(scratch, ignore_errors=True)

    lines = []
    for name, passed, detail in all_results:
        lines.append(f"{'PASS' if passed else 'FAIL'}\t{name}\t{detail}")
    (evidence / "checks.tsv").write_text("\n".join(f"{'PASS' if ok else 'FAIL'}\t{name}" for name, ok, _ in all_results) + "\n")
    (evidence / "run.log").write_text("\n\n".join(lines) + "\n")
    for name, passed, _ in all_results:
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
    failed = [(name, detail) for name, ok, detail in all_results if not ok]
    if failed:
        print(f"Evidence: {evidence}")
        print(f"Scratch payload directory removed: {not os.path.exists(scratch)}")
        print("Failed checks:")
        for name, detail in failed:
            print(f"- {name}\n{detail}", file=sys.stderr)
        return 1
    print(f"Scratch payload directory removed: {not os.path.exists(scratch)}")
    print(f"Evidence: {evidence}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
