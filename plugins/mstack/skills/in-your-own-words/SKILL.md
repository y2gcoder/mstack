---
name: in-your-own-words
description: "Restate the user's goal and the problem they want to solve."
disable-model-invocation: true
argument-hint: "[task or problem]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# in-your-own-words

Read and follow the [mstack entry point instructions](../mstack/references/run-workflow.md). Restate in your own words what you think the user's goals are and what problem they're trying to solve, grounded in the user's arguments and the conversation.

Reply with the restatement alone. Omit guesses about causes, new solutions, and follow-up questions. End the turn before investigating or implementing the task.
