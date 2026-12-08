---
name: sharpen
description: "Deepen a task without expanding its scope, then rewrite the prompt."
disable-model-invocation: true
argument-hint: "[prompt to rewrite]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# sharpen

Follow the [mstack entry point instructions](../mstack/references/run-workflow.md), using the user's arguments as the task. The task is the prompt to rewrite.

I want a deeper version of this task, not a bigger one. Before rewriting it, do four things:

1. Say what a top professional in this field would do here that I'm not asking for.
2. Name the rawest material they would start from instead of what has already been digested for me.
3. Name the specific methods and tools they would use.
4. Say what, other than you or me, would show the result is right.

Then rewrite my prompt to ask for exactly that.

Have the rewritten prompt ask the agent to prototype any choice an experiment can settle and recommend an option based on what it observed. Leave product or preference choices that no experiment can settle for me to make.
