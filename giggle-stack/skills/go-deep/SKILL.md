---
name: go-deep
description: "Use for /go-deep: make a task deeper, not bigger. Asks what a top professional would do, which raw material they would start from, which methods and tools they would use, and what independent evidence would show the result is right, then rewrites the prompt."
disable-model-invocation: true
---

# Go deep

The user wants a deeper version of their task, not a bigger one. Keep the scope they gave. Raise the standard of the work inside it.

Before you rewrite the prompt, answer these four questions about the task:

1. What would a top professional in this field do here that the user is not asking for?
2. What is the rawest material that professional would start from, instead of what has already been digested for the user? Name the actual source: the code, the logs, the data, the spec, the primary document.
3. Which specific methods and tools would they use?
4. What evidence, other than you or the user, would show the result is right? Name a check that can fail, such as a test, a measurement, a reproduction, or an outside source.

Then rewrite the user's prompt so it asks for exactly that. Keep the user's goal and voice. Do not add new deliverables or widen the scope. Have the rewritten prompt ask the agent to settle any choice an experiment can settle by trying it. Leave product or preference choices that no experiment can settle to the user.

Finally, show the user your four answers and the rewritten prompt, then stop. Do not start the task. Wait for the user to edit the prompt or tell you to run it.
