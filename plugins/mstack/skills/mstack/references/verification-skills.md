# Project verification skills

## Placement

1. Find the active [project adapter](project-adapter.md#lookup) from the target checkout. A repository adapter takes precedence over a user adapter. When a user adapter is active, put the entire skill under `skills/<skill>/` beside that adapter. This is `<runtime config dir>/mstack/projects/<owner>/<repo>/skills/<skill>/` and uses the same `CODEX_HOME` or `CLAUDE_CONFIG_DIR` resolution as the adapter. With a repository adapter or no adapter, use the runtime's repository skill directory (`.agents/skills/<skill>/` in Codex or `.claude/skills/<skill>/` in Claude Code), following the repository's instructions for its skill directory.
2. After choosing the skill name, show and confirm the absolute skill directory and the adapter file to be edited, if any, before writing. An explicit request that already approves those actual paths satisfies this confirmation. Use that one confirmation for the generator's destination, including its feature map and bundled helpers, models, or proofs.
3. For a user-path skill, have its `SKILL.md` resolve the active checkout at the start of every run with `git rev-parse --show-toplevel` from the invoking checkout. Run project commands and resolve project files from that root. Resolve files shipped with the skill from its own directory. Use the active checkout for coverage and sync records. Verify through those same paths during the generator's proof.
4. Once the skill passes its prescribed proof, reread the active user adapter and add its reference under `## Verification surface`. Use the appropriate label and a path relative to `project.md`, as shown below. Add the heading if absent. Preserve the existing slot instructions, every other reference, and the other slots. If the same entry already exists, leave it in place. Edit only that slot and read it back to confirm the reference resolves to the generated skill. Use the runtime's normal file permissions for the skill and adapter. mstack discovers user-path skills through the adapter.

```markdown
## Verification surface

- App verification: `skills/verify-service/SKILL.md`
- Formal verification: `skills/verify-queue-invariant/SKILL.md`
```

## Lookup

Resolve the [active project adapter](project-adapter.md#lookup) from the invoking checkout. Read its Verification surface slot. Resolve `App verification` and `Formal verification` paths from the directory containing the active adapter, and open the relevant `SKILL.md` by path. For inspection of both kinds, check each named file and read its instructions to establish what it verifies. Report missing or unreadable targets with their paths.

Keep following free-form instructions in the slot. Resolve existing project-local paths, named skills, and documented verification procedures as the project's instructions specify. When a kind has no usable entry in the active slot, continue looking for it in the project's skill directories and documented procedures.
