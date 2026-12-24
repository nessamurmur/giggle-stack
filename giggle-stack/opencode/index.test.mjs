// Behaviour test for the OpenCode plugin. Run from the repo root: node --test giggle-stack/opencode/index.test.mjs
// Needs python3 on PATH, since the hook runs giggle-stack/hooks/check-pr-body.py.
import assert from "node:assert/strict"
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { homedir, tmpdir } from "node:os"
import path from "node:path"
import { after, before, test } from "node:test"
import { fileURLToPath } from "node:url"
import plugin from "./index.js"

const HERE = path.dirname(fileURLToPath(import.meta.url))

const GOOD = "## Why\nUsers can undo a save.\n\n## Summary\nSaves undo.\n\n## Evidence\nNot verified.\n\n## Risk\nEasy to undo. Revert.\n"
const commands = new Map()
const prompts = []
let hook

const SKILLS = [
  { id: "ketchup", description: "giggle-stack wrapper", path: "/x/giggle-stack/skills/ketchup/SKILL.md" },
  { id: "why", description: "giggle-stack wrapper of a pstack command", path: "/x/giggle-stack/giggle-stack/skills/why/SKILL.md" },
  { id: "poteto-mode", description: "poteto's agent style", path: "/x/plugins/harness/pstack/claude-code/skills/poteto-mode/SKILL.md" },
  { id: "unslop", description: "Edit prose", path: "/x/plugins/pstack/skills/unslop/SKILL.md" },
  { id: "deslop", description: "Remove AI code slop", path: "/x/giggle-stack/giggle-stack/skills/deslop/SKILL.md" },
  { id: "principle-fix-root-causes", description: "Debugging", path: "/x/plugins/harness/pstack/claude-code/skills/principle-fix-root-causes/SKILL.md" },
  { id: "review", description: "skill named like a built-in", path: "/x/giggle-stack/skills/review/SKILL.md" },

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

test("every local command attaches its own skill, preserving the request and any attachments", async () => {
  const folder = path.join(HERE, "../skills")
  const local = readdirSync(folder).map(id => ({ id, path: path.join(folder, id, "SKILL.md"), description: id }))
  const loaded = new Map()
  const pstack = SKILLS.find(skill => skill.id === "poteto-mode")
  await plugin.setup(fakeContext(loaded, prompts, () => {}, { skills: [...local, pstack] }))
  const names = local.map(skill => skill.id).filter(id => !id.startsWith("principle-")).sort()
  assert.deepEqual([...loaded.keys()].sort(), names)
  const { wrap } = JSON.parse(readFileSync(path.join(HERE, "../pstack-commands.json")))
  for (const name of names) {
    const prompt = { text: "Explain $ARGUMENTS.", skills: [{ id: "extra" }] }
    await loaded.get(name).execute({ sessionID: "ses_1", prompt, delivery: "queue" })
    const upstream = wrap.includes(name) || ["create-voice-skill", "giggle-help", "giggle-mode", "giggle-squad", "setup-giggle-stack"].includes(name)
    const hint = upstream ? "\n\npstack's skills folder: /x/plugins/harness/pstack/claude-code/skills" : ""
    assert.deepEqual(prompts.at(-1), {
      sessionID: "ses_1", delivery: "queue", text: "Explain $ARGUMENTS." + hint,
      skills: [{ id: "extra" }, { id: name }],
    }, name)
  }
})

test("leaves built-ins alone and never offers a bare pstack skill as a local command", async () => {
  const loaded = new Map()
  const skills = ["why", "poteto-help", "poteto-mode", "statechart", "unslop", "new-thing"].map(id => ({ id, path: `/x/pstack/skills/${id}/SKILL.md` }))
  await plugin.setup(fakeContext(loaded, [], () => {}, { skills }))
  assert.deepEqual([...loaded.keys()], [])
  assert.deepEqual([...commands.keys()].sort(), ["deslop", "fix-ci", "ketchup", "why"])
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
