// giggle-stack's OpenCode plugin. Add this folder to `plugins` in opencode.jsonc.
// No dependencies. Plugin.define from @opencode/plugin returns its argument, so this exports the object directly.
import { spawnSync } from "node:child_process"
import { existsSync } from "node:fs"
import { readFile } from "node:fs/promises"
import { homedir } from "node:os"
import path from "node:path"
import { fileURLToPath } from "node:url"

const SCRIPT = fileURLToPath(new URL("../hooks/check-pr-body.py", import.meta.url))
const PR_COMMAND = /\b(gh|glab)\b[\s\S]*\b(pr|mr)\b/
const PR_TOOL = /((create|update)_(pull|merge)|save_merge)_request$/i
const LOCAL_SKILL = /\/(giggle-stack|cursor-team-kit)\/skills\//
const PSTACK_SKILL = /\/pstack\/(claude-code\/)?skills\//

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

export default {
  id: "giggle-stack",
  async setup(ctx) {
    const { wrap } = JSON.parse(await readFile(new URL("../pstack-commands.json", import.meta.url), "utf8"))
    const needsPstack = new Set([...wrap, "create-voice-skill", "giggle-help", "giggle-mode", "giggle-squad", "setup-giggle-stack"])
    const taken = new Set((await ctx.command.list()).data.map(command => command.name))
    let skills = []
    let pstackDir
    const refresh = async () => {
      const all = (await ctx.skill.list()).data
      skills = all.filter(({ path, id }) => LOCAL_SKILL.test(path) && !id.startsWith("principle-") && !taken.has(id))
      const one = all.find(skill => PSTACK_SKILL.test(skill.path))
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
            if (needsPstack.has(id) && pstackDir) text += `\n\npstack's skills folder: ${pstackDir}`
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
