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

const SKILLS = [
  { id: "ketchup", description: "pstack command the user types", path: "/x/plugins/harness/pstack/claude-code/skills/ketchup/SKILL.md" },
  { id: "why", description: "giggle-stack wrapper of a pstack command", path: "/x/giggle-stack/giggle-stack/skills/why/SKILL.md" },
  { id: "statechart", description: "pstack command giggle-stack drops", path: "/x/plugins/pstack/skills/statechart/SKILL.md" },
  { id: "new-thing", description: "pstack skill pstack-commands.json doesn't sort yet", path: "/x/plugins/pstack/skills/new-thing/SKILL.md" },
  { id: "poteto-mode", description: "poteto's agent style", path: "/x/plugins/harness/pstack/claude-code/skills/poteto-mode/SKILL.md" },
  { id: "unslop", description: "Edit prose", path: "/x/plugins/pstack/skills/unslop/SKILL.md" },
  { id: "deslop", description: "Remove AI code slop", path: "/x/giggle-stack/giggle-stack/skills/deslop/SKILL.md" },
  { id: "principle-fix-root-causes", description: "Debugging", path: "/x/plugins/harness/pstack/claude-code/skills/principle-fix-root-causes/SKILL.md" },
  { id: "review", description: "pstack skill named like a built-in", path: "/x/plugins/pstack/skills/review/SKILL.md" },
  { id: "go-deep", description: "giggle-stack skill", path: "/x/giggle-stack/giggle-stack/skills/go-deep/SKILL.md" },
  { id: "docx", description: "someone else's skill", path: "/x/.claude/skills/docx/SKILL.md" },
  { id: "fix-ci", description: "cursor-team-kit skill, if still installed", path: "/x/plugins/cursor-team-kit/skills/fix-ci/SKILL.md" },
  { id: "principle-usefulness", description: "giggle-stack principle", path: "/x/giggle-stack/giggle-stack/skills/principle-usefulness/SKILL.md" },
]

// Commands registered through transforms, rebuilt on reload() like OpenCode does.
function fakeContext(commands, prompts, onHook, { skills = SKILLS, events = [] } = {}) {
  const transforms = []
  const rebuild = () => {
    commands.clear()
    for (const callback of transforms) callback({ add: (command) => commands.set(command.name, command) })
  }
  return {
    location: { directory: tmpdir() },
    skill: { list: async () => ({ data: skills }) },
    event: {
      subscribe: async function* ({ types }) {
        assert.deepEqual(types, ["skill.updated"])
        yield* events
      },
    },
    command: {
      list: async () => ({ data: [{ name: "init" }, { name: "review" }] }),
      transform: async (callback) => {
        transforms.push(callback)
        rebuild()
      },
      reload: async () => rebuild(),
    },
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
    cpSync(path.join(HERE, "..", "pstack-commands.json"), path.join(root, "pstack-commands.json"))
    const dir = path.join(root, "opencode", "commands")
    for (const name of readdirSync(dir)) {
      const file = path.join(dir, name)
      writeFileSync(file, readFileSync(file, "utf8").replace(/\r?\n/g, "\r\n"))
    }
    const { default: copy } = await import(pathToFileURL(path.join(root, "opencode", "index.js")).href)
    const loaded = new Map()
    await copy.setup(fakeContext(loaded, [], () => {}, { skills: [] }))
    assert.deepEqual([...loaded.keys()].sort(), ["giggle-mode", "giggle-squad", "go-deep", "pr-description", "setup-giggle-stack"])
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

test("checks GitLab's save_merge_request on create and on description edits", () => {
  const save = (input) => () => hook({ tool: "gitlab_save_merge_request", input: { project_id: "g/p", ...input } })
  assert.throws(save({ title: "t", description: "Fixes the build" }), /Missing headings/)
  assert.throws(save({ merge_request_iid: 4, description: "x" }), /Missing headings/)
  assert.doesNotThrow(save({ merge_request_iid: 4, add_labels: ["bug"] }))
  assert.doesNotThrow(save({ title: "t", description: GOOD }))
})

test("registers the four giggle-stack commands and sends the template with the argument", async () => {
  for (const name of ["giggle-mode", "giggle-squad", "go-deep", "pr-description", "setup-giggle-stack"]) assert.ok(commands.has(name), name)
  for (const command of commands.values()) assert.ok(command.description, `${command.name} has a description`)
  await commands.get("go-deep").execute({ sessionID: "ses_1", prompt: { text: "Explain the cache." }, delivery: "queue" })
  const sent = prompts.at(-1)
  assert.equal(sent.sessionID, "ses_1")
  assert.equal(sent.delivery, "queue")
  assert.match(sent.text, /Load the `go-deep` skill/)
  assert.match(sent.text, /Explain the cache\.$/)
  assert.doesNotMatch(sent.text, /\$ARGUMENTS|^---/)
})

test("adds a command for each giggle-stack and cursor-team-kit skill and each pstack command in the wrap group, except principles and taken names", () => {
  // poteto-mode is owned by giggle-mode, unslop is agent-only, statechart is dropped, new-thing is unsorted.
  assert.deepEqual([...commands.keys()].sort(), ["deslop", "fix-ci", "giggle-mode", "giggle-squad", "go-deep", "ketchup", "pr-description", "setup-giggle-stack", "why"])
  assert.equal(commands.get("deslop").description, "Remove AI code slop")
})

test("a skill command attaches its skill to the prompt and keeps the user's text and attachments", async () => {
  await commands.get("deslop").execute({
    sessionID: "ses_2",
    prompt: { text: "src/app.ts", skills: [{ id: "unslop" }] },
    delivery: "steer",
  })
  const sent = prompts.at(-1)
  assert.equal(sent.sessionID, "ses_2")
  assert.equal(sent.delivery, "steer")
  assert.equal(sent.text, "src/app.ts")
  assert.deepEqual(sent.skills, [{ id: "unslop" }, { id: "deslop" }])
  await commands.get("ketchup").execute({ sessionID: "ses_2", prompt: { text: "" }, delivery: "steer" })
  assert.ok(prompts.at(-1).text.length > 0, "an empty argument still sends text")
})

test("a wrapped pstack command names pstack's skills folder, so the wrapper reads pstack's copy without searching", async () => {
  await commands.get("why").execute({ sessionID: "ses_3", prompt: { text: "why is the cache keyed by user?" }, delivery: "steer" })
  const sent = prompts.at(-1)
  assert.equal(sent.text, "why is the cache keyed by user?\n\npstack's skills folder: /x/plugins/harness/pstack/claude-code/skills")
  assert.deepEqual(sent.skills, [{ id: "why" }])
  await commands.get("deslop").execute({ sessionID: "ses_3", prompt: { text: "src/app.ts" }, delivery: "steer" })
  assert.equal(prompts.at(-1).text, "src/app.ts", "a giggle-stack skill of its own gets no folder line")
})

test("rebuilds the skill commands when skills change", async () => {
  const skills = SKILLS.slice(0, 1)
  const loaded = new Map()
  let changed
  const updated = new Promise((resolve) => (changed = resolve))
  async function* events() {
    yield { type: "skill.updated" }
    changed()
  }
  const ctx = fakeContext(loaded, [], () => {}, { skills })
  ctx.event.subscribe = () => events()
  const cleanup = await plugin.setup(ctx)
  assert.ok(loaded.has("ketchup") && !loaded.has("deslop"))
  skills.push(SKILLS.find((skill) => skill.id === "deslop"))
  await updated
  await new Promise((resolve) => setImmediate(resolve))
  assert.ok(loaded.has("deslop"), "deslop appears after skill.updated")
  if (cleanup) await cleanup()
})
