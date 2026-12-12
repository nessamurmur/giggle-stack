---
name: pr-description
description: "Use when writing or editing any PR or MR body, including gh pr create/edit, glab mr create/update and GitHub or GitLab tools."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: HumanLayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

# PR description

Use this template. Keep the review under a minute.

```markdown
## Why

<One or two sentences. What can a user do now, or what stopped hurting?>

## Summary

<Use this diff or a clearer tree, diagram or pseudocode. Two visuals at most.>

~~~diff
- <Previous behavior>
+ <New behavior>
~~~

## Evidence

Before: <screenshot, output, or failing test>
After: <screenshot, output, or passing test>

<If nothing was run, write "Not verified" and say what is missing.>

## Risk

**Can we undo it?** <Easy to undo, hard to undo, or can't undo.> <One sentence on why.>

**What it affects.** <Who or what could break: users, other code, data, layout, mobile.>
```

## Rules

- Start with Why. Use the repo's glossary and include any sections its template or checklist requires. Omit forbidden names and IDs.
- Link long logs, commit lists and tables.
- Pass the file with `--body-file` for `gh` or `--description-file` for `glab` to avoid quoting errors.
- Use plain words. Run `unslop` if installed.

## Evidence

Show the real artifact.

- For app UI changes, use [make-verification-video](../make-verification-video/SKILL.md). Upload the MP4 through the web editor or link it where reviewers can open it. Body files carry only text. Link the subtitles where supported. Include the commit SHA and what the recording does and does not prove. If you cannot make or publish the video, attach screenshots and explain why.
- Otherwise show the exact command and its output before and after. For a regression, name the failing case and show the fix passing it.

## Risk

Destructive changes are never easy to undo. Name any deploy order, backfill or data loss that complicates rollback. Identify everyone and everything at risk.
