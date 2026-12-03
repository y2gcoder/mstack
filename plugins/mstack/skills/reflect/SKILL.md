---
name: reflect
description: "Review a session for durable lessons and propose changes to existing skills."
disable-model-invocation: true
argument-hint: "[session focus or transcript path]"
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# reflect

Read and follow the [shared Reflect workflow](../mstack/upstream/pstack/skills/reflect/SKILL.md), using the user's arguments to identify the session or focus.
