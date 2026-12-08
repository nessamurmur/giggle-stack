// Behaviour test for the OpenCode plugin. Run from the repo root: node --test giggle-stack/opencode/index.test.mjs
// Needs python3 on PATH, since the hook runs giggle-stack/hooks/check-pr-body.py.
import assert from "node:assert/strict"
import { cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { homedir, tmpdir } from "node:os"
import path from "node:path"
import { after, before, test } from "node:test"
import { fileURLToPath, pathToFileURL } from "node:url"
import plugin from "./index.js"

const HERE = path.dirname(fileURLToPath(import.meta.url))

const GOOD = "## Why\nUsers can undo a save.\n\n## Summary\nSaves undo.\n\n## Evidence\nNot verified.\n\n## Risk\nEasy to undo. Revert.\n"
const commands = new Map()
const prompts = []
let hook

function fakeContext(commands, prompts, onHook) {
  return {
    location: { directory: tmpdir() },
    command: { transform: async (callback) => callback({ add: (command) => commands.set(command.name, command) }) },
    session: { prompt: async (input) => prompts.push(input) },
    tool: {
      hook: async (name, callback) => {
        assert.equal(name, "execute.before")
        onHook(callback)
      },
    },
  }
}

// A folder under the home directory, so a test can name it as `~/<name>`.
const homeDir = mkdtempSync(path.join(homedir(), ".giggle-opencode-test-"))
after(() => rmSync(homeDir, { recursive: true, force: true }))

before(async () => {
  for (const key of Object.keys(process.env)) if (key.startsWith("PR_DESCRIPTION_HOOK")) delete process.env[key]
  await plugin.setup(fakeContext(commands, prompts, (callback) => (hook = callback)))
})

const shell = (command) => hook({ tool: "shell", input: { command } })

test("blocks a gh pr create body without the headings", () => {
  assert.throws(() => shell('false && gh pr create --body "x"'), /Missing headings/)
})

test("allows a body with all four headings and the undo answer", () => {
  assert.doesNotThrow(() => shell(`false && gh pr create --title t --body '${GOOD}'`))
})

test("allows shell commands that are not PR calls", () => {
  assert.doesNotThrow(() => shell("ls -la && git status"))
})

test("resolves a ~/ workdir from the home directory, as OpenCode's shell does", () => {
  writeFileSync(path.join(homeDir, "bad.md"), "no headings\n")
  const workdir = `~/${path.basename(homeDir)}`
  assert.throws(() => hook({ tool: "shell", input: { command: "false && gh pr create -t t -F bad.md", workdir } }), /Missing headings/)
})

test("allows a call whose input it cannot read", () => {
  assert.doesNotThrow(() => hook({ tool: "shell", input: { command: "gh pr view 1", workdir: 123 } }))
  assert.doesNotThrow(() => hook({ tool: "shell", input: null }))
  assert.doesNotThrow(() => hook({ tool: "shell" }))
})

test("loads command templates checked out with CRLF line endings", async () => {
  const root = mkdtempSync(path.join(tmpdir(), "giggle-opencode-crlf-"))
  try {
    cpSync(HERE, path.join(root, "opencode"), { recursive: true })
    mkdirSync(path.join(root, "hooks"))
    cpSync(path.join(HERE, "..", "hooks", "check-pr-body.py"), path.join(root, "hooks", "check-pr-body.py"))
    const dir = path.join(root, "opencode", "commands")
    for (const name of readdirSync(dir)) {
      const file = path.join(dir, name)
      writeFileSync(file, readFileSync(file, "utf8").replace(/\r?\n/g, "\r\n"))
    }
    const { default: copy } = await import(pathToFileURL(path.join(root, "opencode", "index.js")).href)
    const loaded = new Map()
    await copy.setup(fakeContext(loaded, [], () => {}))
    assert.deepEqual([...loaded.keys()].sort(), ["giggle-mode", "go-deep", "pr-description"])
    assert.equal(loaded.get("go-deep").description, "Rewrite a prompt so the task is deeper, not bigger (giggle-stack)")
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})

test("blocks a PR tool call with a bad body", () => {
  assert.throws(
    () => hook({ tool: "github_create_pull_request", input: { owner: "o", repo: "r", title: "t", body: "x" } }),
    /Missing headings/,
  )
})

test("registers the three commands and sends the template with the argument", async () => {
  assert.deepEqual([...commands.keys()].sort(), ["giggle-mode", "go-deep", "pr-description"])
  for (const command of commands.values()) assert.ok(command.description, `${command.name} has a description`)
  await commands.get("go-deep").execute({ sessionID: "ses_1", prompt: { text: "Explain the cache." }, delivery: "queue" })
  const sent = prompts.at(-1)
  assert.equal(sent.sessionID, "ses_1")
  assert.equal(sent.delivery, "queue")
  assert.match(sent.text, /Load the `go-deep` skill/)
  assert.match(sent.text, /Explain the cache\.$/)
  assert.doesNotMatch(sent.text, /\$ARGUMENTS|^---/)
})
