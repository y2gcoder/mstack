---
name: in-your-own-words
description: "Restate the user's goal and the problem they want to solve."
disable-model-invocation: true
argument-hint: "[task or problem]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# in-your-own-words

Read and follow the [mstack entry point instructions](../mstack/references/run-pstack.md). Before replying, open and read the bundled [in-your-own-words skill](../mstack/upstream/pstack/skills/in-your-own-words/SKILL.md) in full and run it on the user's arguments.

Reply with the restatement alone, grounded in the conversation. Omit guesses about causes, new solutions, and follow-up questions. End the turn before investigating or implementing the task.
