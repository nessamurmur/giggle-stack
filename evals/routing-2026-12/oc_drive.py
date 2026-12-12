#!/usr/bin/env python3
"""Drive one OpenCode 2 run through its server API, since `opencode run` does not expand slash commands.

  oc_drive.py <run root> <command|prompt> <name> <text> <provider/model> <port> <timeout s> <out prefix>

`command` runs the named slash command with <text> as its arguments, as typing `/<name> <text>` does. `prompt`
sends <text> with skill <name> attached, as typing `@<name> <text>` does (no skill when <name> is empty). Writes
<out>.json with every message of the session, and <out>.server.log.
"""
import base64, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

OPENCODE = os.environ.get("OPENCODE", "opencode")


def main(root, kind, name, text, model, port, timeout, out):
    port, timeout = int(port), int(timeout)
    home, repo = os.path.join(root, "home"), os.path.join(root, "tally")
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home + "/.config", XDG_DATA_HOME=home + "/.local/share",
               XDG_STATE_HOME=home + "/.local/state", XDG_CACHE_HOME=home + "/.cache")
    log = open(out + ".server.log", "w")
    srv = subprocess.Popen([OPENCODE, "serve", "--port", str(port)], cwd=repo, env=env, stdout=log,
                           stderr=subprocess.STDOUT)
    try:
        pw = None
        for _ in range(90):
            time.sleep(1)
            m = re.search(r"server password (\S+)", open(out + ".server.log").read())
            if m:
                pw = m.group(1)
                break
        auth = "Basic " + base64.b64encode(("opencode:%s" % pw).encode()).decode()

        def api(method, path, body=None, wait=60):
            req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), method=method,
                                         data=json.dumps(body).encode() if body is not None else None,
                                         headers={"Authorization": auth, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=wait) as r:
                    b = r.read()
                    return json.loads(b) if b else None
            except urllib.error.HTTPError as e:
                raise RuntimeError("%s %s -> %s %s" % (method, path, e.code, e.read()[:500]))

        provider, mid = model.split("/", 1)
        s = api("POST", "/api/session", {"model": {"providerID": provider, "id": mid}, "location": {"directory": repo},
                                          "permissions": [{"action": "*", "resource": "*", "effect": "allow"}]})
        sid = s.get("id") or s["data"]["id"]
        if kind == "command":
            api("POST", "/api/session/%s/command" % sid, {"name": name, "text": text})
        else:
            body = {"text": text}
            if name:
                body["skills"] = [{"id": name}]
            api("POST", "/api/session/%s/prompt" % sid, body)
        status = "done"
        try:
            api("POST", "/api/experimental/session/%s/wait" % sid, {}, wait=timeout)
        except Exception as e:  # the per-case time cap, the counterpart of Claude Code's --max-turns
            status = "timeout (%s)" % type(e).__name__
            try:
                api("POST", "/api/session/%s/interrupt" % sid, {})
                time.sleep(3)
            except Exception:
                pass
        pages, cur = [], None
        while len(pages) < 30:
            q = "/api/session/%s/message?limit=200&" % sid + ("cursor=" + urllib.parse.quote(cur) if cur else "order=asc")
            page = api("GET", q)
            pages.append(page)
            cur = (page.get("cursor") or {}).get("next")
            if not cur or not page.get("data"):
                break
        json.dump({"session": sid, "status": status, "pages": pages}, open(out + ".json", "w"))
        print(status)
    finally:
        srv.terminate()
        try:
            srv.wait(10)
        except subprocess.TimeoutExpired:
            srv.kill()


if __name__ == "__main__":
    main(*sys.argv[1:9])
