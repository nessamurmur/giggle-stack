# Summary examples

Reference for the `pr-description` skill. Pick one form, or two at most, for the Summary section. These forms come from the `show-me` skill. See [CREDITS.md](CREDITS.md).

## Logic or an algorithm

Show it as pseudocode.

```text
on(save)
  if content is unchanged
    return cached result
  write new content
  return fresh result
```

## Runtime control flow

Show it as a call tree.

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

## UI structure

Show it as a component tree. Include the state and module boundaries that matter.

```tsx
<SessionPage> (apps/example/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

## File responsibility or a broad refactor

Show it as a shallow file tree.

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

## Component interaction or data flow

Show it as a Mermaid diagram.

````markdown
```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```
````

## What changes, when the surrounding shape already exists

Use a `diff`, and match its shape to the topic.

A component change:

```diff
 <SessionPage>
   useSessionEvents()
   <SessionToolbar>
+    <RunSkillButton />
   <SessionTimeline>
+    <SkillResultCard />
```

A file layout change:

```diff
 src/
 ├── commands/
+│   └── show-me.ts       # expands the slash command
 ├── sessions/
-└── transport.ts
+└── transport/
+    ├── client.ts
+    └── stream.ts
```

A call tree change:

```diff
 submitForm
   createSession
     persistPrompt
+    expandSkillMention
     launchAgent
-  navigateToSession
+  navigateToSession
+    subscribeToEvents
```

A state or control flow change:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
+  invalidate cache
```

## Most of the code is new

Show the whole block when most of it is new, when leaving out context would hide ownership or order, or when the reader needs a copyable target shape.

```ts
function expandSkill(command: string): string {
  const skillName = command.slice(1);
  return `use the ${skillName} skill`;
}
```

## A complete body

````markdown
## Why

Saving an unchanged note no longer rewrites it, so the "last edited" time stops jumping.

## Summary

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
```

## Evidence

Before: saving an unchanged note moved "last edited" from 10:02 to 10:05.
After: the same save leaves it at 10:02. Output of `npm test -- save.test.ts`: 4 passed.

## Risk

**Can we undo it?** Easy to undo. Reverting the commit restores the old behavior, and no data changes.

**What it affects.** Any code that relied on a save to refresh the "last edited" time.
````
