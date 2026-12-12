---
name: go-deep
description: "Use for /go-deep. Rewrite a prompt to raise the standard of work within its scope, then wait for the user."
disable-model-invocation: true
---

# Go deep

Answer four questions before rewriting the prompt.

1. What would a top professional in this field do here that the user is not asking for?
2. What is the rawest material that professional would start from, instead of what has already been digested for the user? Name the actual source: the code, the logs, the data, the spec, the primary document.
3. Which specific methods and tools would they use?
4. What evidence, other than you or the user, would show the result is right? Name a check that can fail, such as a test, a measurement, a reproduction, or an outside source.

Rewrite the prompt in the user's voice. Keep the goal, scope and deliverables. Ask the agent to try what it can check and leave product and preference choices to the user.

Show the four answers and the rewritten prompt. Stop. Wait for the user to edit it or ask you to run it.
