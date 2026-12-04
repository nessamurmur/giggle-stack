---
name: pr-description
description: "Use whenever you write, edit, or fill in a pull request or merge request body: before `gh pr create`, `gh pr edit`, `glab mr create`, `glab mr update`, or any GitHub or GitLab tool that opens or edits one. Sets the body to four sections: Why, Summary, Evidence, Risk."
metadata:
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: HumanLayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

# PR description

Write the body of every pull request or merge request with this template. A reviewer reads it in under a minute.

```markdown
## Why

<One or two sentences. What can a user do now, or what stopped hurting?>

## Summary

<The smallest picture that makes the point: pseudocode, call tree, file tree, diagram, or diff. At most two.>

## Evidence

Before: <screenshot, output, or failing test>
After: <screenshot, output, or passing test>

<If nothing was run, write "Not verified" and say what is missing.>

## Risk

**Can we undo it?** <Easy to undo, hard to undo, or can't undo.> <One sentence on why.>

**What it affects.** <Who or what could break: users, other code, data, layout, mobile.>
```

## Rules

- Skip preambles. Start with the Why.
- Use the domain words in the repo's `GLOSSARY.md` if it has one.
- Link logs, SHA lists, and metric tables. Do not paste them.
- If the repo has its own PR template or Ready to merge checklist, follow it and add its sections to this template. If the repo forbids ticket IDs or bot or person names in a body, leave them out.
- Write the body to a file and pass it with `--body-file` (`gh`) or `--description-file` (`glab`). Quoting a long body inline breaks easily.
- Run the body through the `unslop` skill if it is installed. Use plain words, not metaphors.

## Summary

Pick the smallest picture that makes the key point, and use at most two. Put each next to the one or two sentences it supports. Keep only the calls, files, props, states, and boundaries the reviewer needs. [examples.md](examples.md) has an example of each form.

## Evidence

Show the real artifact, not a stand-in for it.

- For a UI or CLI change a user can see, make the video with the `make-verification-video` skill and put the MP4 in this section. `--body-file` sends only text, so upload the MP4 through the GitHub or GitLab web editor, or link it from a place reviewers can open. Browser recordings have their captions burned in. Link the `.srt` too only where the host accepts it. A terminal recording has no captions. Put the commit SHA and the skill's note on what the video does and does not prove next to it. If the video cannot be made or published here, attach screenshots and say why there is no video.
- For anything else, show the exact command and its output, before and after. For a test, name the test that fails before and passes after, in pseudocode.
- If you ran nothing, write "Not verified" and say what is missing. A reviewer must not mistake a missing check for a passing one.

## Risk

Answer "Can we undo it?" with one of three phrases, then one sentence on why.

- Easy to undo. Example: "Easy to undo. Reverting the commit restores the old behavior, and no data changes."
- Hard to undo. Name the step that makes it hard, such as a deploy order or a data backfill.
- Can't undo. Example: "Can't undo. The migration drops the `legacy_id` column, so a revert leaves the data gone."

Destructive actions and hard-to-reverse decisions are never "easy to undo".

Then say what it affects. Name who or what could break: users, other code, data, layout, mobile. Name every case you can think of.

## The hook

A giggle-stack hook checks the body when an agent runs `gh pr create`, `gh pr edit`, `glab mr create`, `glab mr update`, or a GitHub or GitLab tool that opens or edits a pull request. It blocks a body that lacks the H2 headings (## Why, ## Summary, ## Evidence, ## Risk). If it blocks you, rewrite the body with this template and run the command again. Do not turn the hook off.
