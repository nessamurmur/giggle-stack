// Behaviour test for the OpenCode plugin. Run from the repo root: node --test giggle-stack/opencode/
// Needs python3 on PATH, since the hook runs giggle-stack/hooks/check-pr-body.py.
import assert from "node:assert/strict"
import { tmpdir } from "node:os"
import { before, test } from "node:test"
import plugin from "./index.js"

const GOOD = "## Why\nUsers can undo a save.\n\n## Summary\nSaves undo.\n\n## Evidence\nNot verified.\n\n## Risk\nEasy to undo. Revert.\n"
const commands = new Map()
const prompts = []
let hook

before(async () => {
  for (const key of Object.keys(process.env)) if (key.startsWith("PR_DESCRIPTION_HOOK")) delete process.env[key]
  const ctx = {
    location: { directory: tmpdir() },
    command: { transform: async (callback) => callback({ add: (command) => commands.set(command.name, command) }) },
    session: { prompt: async (input) => prompts.push(input) },
    tool: {
      hook: async (name, callback) => {
        assert.equal(name, "execute.before")
        hook = callback
      },
    },
  }
  await plugin.setup(ctx)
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
