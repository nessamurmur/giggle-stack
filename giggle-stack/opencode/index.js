// giggle-stack's OpenCode plugin. Add this folder to `plugins` in opencode.jsonc.
//
// - Commands: /giggle-mode, /giggle-squad, /go-deep, /pr-description and /setup-giggle-stack, from the templates in ./commands/.
// - Skill commands: one per giggle-stack and (if installed) cursor-team-kit skill, and one per pstack skill in the `wrap`
//   group of ../pstack-commands.json, the pstack commands a user types. pstack skills that giggle-stack replaces or that
//   only agents load get none. Each attaches its skill to the prompt, like typing @<skill>. A name that another
//   command already has keeps that command. The list is rebuilt when OpenCode's skills change. A command for a `wrap`
//   skill names pstack's skills folder in its prompt, so giggle-stack's wrapper reads pstack's copy without searching.
// - Hook: runs ../hooks/check-pr-body.py before shell and PR/MR tool calls, feeding it the JSON Claude Code would.
//   Exit 2 blocks the call with the script's message. Anything else, a crash included, allows it, as upstream.
//   PR_DESCRIPTION_HOOK=off and PR_DESCRIPTION_HOOK_LOG work as the README says.
//
// No dependencies. Plugin.define from @opencode/plugin returns its argument, so this exports the object directly.
import { spawnSync } from "node:child_process"
import { existsSync } from "node:fs"
import { readFile } from "node:fs/promises"
import { homedir } from "node:os"
import path from "node:path"
import { fileURLToPath } from "node:url"

const SCRIPT = fileURLToPath(new URL("../hooks/check-pr-body.py", import.meta.url))
const COMMANDS = ["giggle-mode", "giggle-squad", "go-deep", "pr-description", "setup-giggle-stack"]
const PR_COMMAND = /\b(gh|glab)\b[\s\S]*\b(pr|mr)\b/
const PR_TOOL = /((create|update)_(pull|merge)|save_merge)_request$/i
// pstack's Cursor tree (pstack/skills), its Claude Code tree (harness/pstack/claude-code/skills), giggle-stack's
// skills, such as deslop, that have no template in ./commands/, and cursor-team-kit's for anyone who keeps it.
const SKILL_DIR = /\/(pstack|giggle-stack|cursor-team-kit)\/(claude-code\/)?skills\//
const WRAPPED = fileURLToPath(new URL("../pstack-commands.json", import.meta.url))

// OpenCode `execute.before` event ({ tool, input }) → the Claude Code hook JSON the script reads, or undefined to skip.
// Input the hook cannot read is skipped, so the call goes ahead, as upstream.
function payload({ tool, input }, directory) {
  if ((tool === "shell" || tool === "bash") && typeof input?.command === "string" && PR_COMMAND.test(input.command)) {
    const workdir = typeof input.workdir === "string" ? input.workdir : ""
    // OpenCode's shell runs a `~` or `~/...` workdir from the home directory.
    const home = workdir === "~" || workdir.startsWith("~/") ? path.join(homedir(), workdir.slice(1)) : workdir
    return { tool_name: "Bash", tool_input: { command: input.command }, cwd: path.resolve(directory, home) }
  }
  const pr = tool.match(PR_TOOL)
  if (pr) return { tool_name: `mcp__opencode__${pr[0].toLowerCase()}`, tool_input: input, cwd: directory }
}

function check(data) {
  const run = spawnSync("python3", [SCRIPT], { input: JSON.stringify(data), encoding: "utf8", timeout: 10_000 })
  if (run.status === 2) throw new Error(run.stderr.trim() || "Blocked by giggle-stack's pr-description hook.")
}

// A template file is a `description:` frontmatter line, then the prompt.
function parseCommand(text) {
  const [, description, template] = text.match(/^---\r?\ndescription: (.*?)\r?\n---\r?\n([\s\S]*)$/)
  return { description, template: template.trim() }
}

export default {
  id: "giggle-stack",
  async setup(ctx) {
    const commands = await Promise.all(
      COMMANDS.map(async (name) => ({
        name,
        ...parseCommand(await readFile(new URL(`./commands/${name}.md`, import.meta.url), "utf8")),
      })),
    )
    await ctx.command.transform((editor) => {
      for (const { name, description, template } of commands) {
        editor.add({
          name,
          description,
          execute: async ({ sessionID, prompt, delivery }) => {
            const text = template.split("$ARGUMENTS").join(prompt?.text ?? "")
            await ctx.session.prompt({ ...prompt, sessionID, text, delivery })
          },
        })
      }
    })

    const wrapped = new Set(JSON.parse(await readFile(WRAPPED, "utf8")).wrap)
    const offered = (skill) => {
      const [, owner] = (skill.path ?? "").match(SKILL_DIR) ?? []
      if (!owner || skill.id.startsWith("principle-")) return false
      return owner !== "pstack" || wrapped.has(skill.id)
    }
    const taken = new Set([...(await ctx.command.list()).data.map((command) => command.name), ...COMMANDS])
    let skills = []
    let pstackDir
    const refresh = async () => {
      const all = (await ctx.skill.list()).data
      skills = all.filter((skill) => offered(skill) && !taken.has(skill.id))
      const one = all.find((skill) => (skill.path ?? "").match(SKILL_DIR)?.[1] === "pstack")
      pstackDir = one && path.dirname(path.dirname(one.path))
    }
    await refresh()
    await ctx.command.transform((editor) => {
      for (const { id, description } of skills) {
        editor.add({
          name: id,
          description,
          execute: async ({ sessionID, prompt, delivery }) => {
            let text = prompt?.text || `Follow the ${id} skill.`
            if (wrapped.has(id) && pstackDir) text += `\n\npstack's skills folder: ${pstackDir}`
            await ctx.session.prompt({ ...prompt, sessionID, text, skills: [...(prompt?.skills ?? []), { id }], delivery })
          },
        })
      }
    })
    const controller = new AbortController()
    ;(async () => {
      for await (const _ of ctx.event.subscribe({ types: ["skill.updated"], signal: controller.signal })) {
        await refresh()
        await ctx.command.reload()
      }
    })().catch((error) => {
      if (!controller.signal.aborted) console.error("giggle-stack: stopped updating skill commands:", error)
    })
    const cleanup = () => controller.abort()

    if (!existsSync(SCRIPT)) {
      console.error(`giggle-stack: ${SCRIPT} not found, pr-description hook disabled`)
      return cleanup
    }
    await ctx.tool.hook("execute.before", (event) => {
      const data = payload(event, ctx.location.directory)
      if (data) check(data)
    })
    return cleanup
  },
}
