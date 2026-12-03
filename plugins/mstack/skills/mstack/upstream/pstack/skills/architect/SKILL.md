---
name: architect
description: "Sketch types, signatures, and module structure before code, then stay in the loop while implementation fills in. Use for /architect, 'architect this', 'design this', or non-trivial work where jumping to code would lock in the wrong shape."
disable-model-invocation: true
---

# Architect

Trace the systems the change touches. Start from a caller example and identify the state, who owns it, and the guarantees callers need.

Sketch two distinct structures before writing code. Show their types, signatures, and module boundaries. Compare the sketches by state ownership, the number of ways to perform each task, and what callers must know. Pick a shape and give the reason.

For a large or contested design, run [Arena](../arena/SKILL.md) with the same grounding and sketch criteria. Use the `architect-runners` panel from [mstack model profiles](../../../../references/model-profiles.md). Require two distinct structures before choosing.

Show the design and stop when the request is design-only or asks for a checkpoint. When implementation is in scope, use the selected sketch and check it against the caller example. Revisit the design when the same workaround recurs.
