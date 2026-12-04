# Recommend project static analysis

Keep the project read-only and stop after the recommendation.

1. **Find what runs.** Read the project's instructions, manifests and analysis configuration. Inspect scripts, hooks and CI to find which checks run and which packages or paths they cover. In a mixed-language repository, use the directories relevant to the request. Cite the files you inspected and identify what you could not establish.
2. **Find a gap.** Tie each proposed check to a missed defect, an unchecked path or a requirement the user named. For repeated mistakes, use the enforcement order in [Correct](../upstream/pstack/skills/correct/SKILL.md#fix-each-class-at-the-highest-level-that-works). Prefer enabling or configuring an existing tool over introducing another. For a new tool, verify support for the project's language and version against its official documentation. When the current checks cover the stated goal, recommend keeping them.
3. **Show how to prove it.** For each suggested tool or rule, give the project scope, the reason for choosing it, the local command to try, and where it fits in CI. Describe a known bad case that should fail and a valid case that should pass. Label proposed commands as unrun. Call out existing violations or adoption costs when the repo provides evidence for them.
