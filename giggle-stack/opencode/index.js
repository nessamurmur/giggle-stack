// giggle-stack's OpenCode plugin. Add this folder to `plugins` in opencode.jsonc.
//
// - Commands: /giggle-mode, /go-deep and /pr-description, from the templates in ./commands/.
// - Hook: runs ../hooks/check-pr-body.py before shell and PR/MR tool calls, feeding it the JSON Claude Code would.
//   Exit 2 blocks the call with the script's message. Anything else, a crash included, allows it, as upstream.
//   PR_DESCRIPTION_HOOK=off and PR_DESCRIPTION_HOOK_LOG work as the README says.
//
// No dependencies. Plugin.define from @opencode/plugin returns its argument, so this exports the object directly.
import { spawnSync } from "node:child_process"
import { existsSync } from "node:fs"
import { readFile } from "node:fs/promises"
import path from "node:path"
import { fileURLToPath } from "node:url"

const SCRIPT = fileURLToPath(new URL("../hooks/check-pr-body.py", import.meta.url))
const COMMANDS = ["giggle-mode", "go-deep", "pr-description"]
const PR_COMMAND = /\b(gh|glab)\b[\s\S]*\b(pr|mr)\b/
const PR_TOOL = /(create|update)_(pull|merge)_request$/i

// OpenCode `execute.before` event ({ tool, input }) → the Claude Code hook JSON the script reads, or undefined to skip.
function payload({ tool, input }, directory) {
  if ((tool === "shell" || tool === "bash") && PR_COMMAND.test(input.command)) {
    const cwd = input.workdir ? path.resolve(directory, input.workdir) : directory
    return { tool_name: "Bash", tool_input: { command: input.command }, cwd }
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
  const [, description, template] = text.match(/^---\ndescription: (.*)\n---\n([\s\S]*)$/)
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

    if (!existsSync(SCRIPT)) {
      console.error(`giggle-stack: ${SCRIPT} not found, pr-description hook disabled`)
      return
    }
    await ctx.tool.hook("execute.before", (event) => {
      const data = payload(event, ctx.location.directory)
      if (data) check(data)
    })
  },
}
