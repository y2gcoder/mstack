#!/bin/sh
# mstack SessionStart (ADR-0004), Claude Code only. Puts the external-write
# limits and the project adapter in effect into the session context, so
# neither depends on the model reading a file or on an mstack skill being
# invoked. It blocks nothing, and it exits 0 whatever it finds.
case $0 in */*) here=${0%/*} ;; *) here=. ;; esac
payload=$(cat)
[ "${MSTACK_CONTEXT:-on}" = off ] && exit 0
command -v git >/dev/null 2>&1 || exit 0
command -v awk >/dev/null 2>&1 || exit 0
LC_ALL=C; export LC_ALL
cwd=$(printf '%s' "$payload" | awk -v key=cwd -f "$here/jsonfield.awk")
[ -n "$cwd" ] || cwd=$PWD
root=$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null) || exit 0

# <owner>/<repo> from origin, as project-adapter.md's Lookup says: the path after
# the host, no leading slash, no trailing .git. Anything but two plain components
# names no project, so a remote URL cannot point these paths elsewhere.
cfgdir=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
url=$(git -C "$root" remote get-url origin 2>/dev/null)
case $url in
  file://*) slug="" ;;
  *://*) slug=$(printf '%s' "$url" | sed -E 's#^[^:/]+://([^@/]*@)?[^/]*/##; s#/+$##; s#\.git$##') ;;
  *:*) slug=$(printf '%s' "$url" | sed -E 's#^([^@:/]*@)?[^:/]*:##; s#/+$##; s#\.git$##') ;;
  *) slug="" ;;
esac
case $slug in
  */*/*|*..*|./*|*/.|*[!A-Za-z0-9._/-]*|/*|*/) slug="" ;;
  */*) ;;
  *) slug="" ;;
esac

adapter=""
# -L as well as -e: a dangling symlink is an adapter that cannot be read, not a missing one.
if [ -e "$root/.agents/mstack/project.md" ] || [ -L "$root/.agents/mstack/project.md" ]; then adapter="$root/.agents/mstack/project.md"
elif [ -n "$slug" ] && { [ -e "$cfgdir/mstack/projects/$slug/project.md" ] || [ -L "$cfgdir/mstack/projects/$slug/project.md" ]; }; then adapter="$cfgdir/mstack/projects/$slug/project.md"
fi

cat <<'TEXT'
mstack external writes (applies to every request in this session, with or without an mstack skill):
- Update the task ticket and send team chat messages without separate approval unless the operator, repository, or project adapter requires it.
- Push, open or change a PR, create a ticket, comment on a PR, reply to a review, or request a review only after the operator approves that action, or when the operator's instructions, the repository's instructions, or the project adapter's Approval stages slot already allow it. An explicit request to open a PR also approves the ordinary push of your work branch to the PR’s head repository when needed, subject to stricter project instructions.
- Merge, force-push anything but your own work branch with `--force-with-lease`, push a shared branch, deploy, release, or delete remote data only when the operator explicitly asks for that operation, or when one of those sources names that operation as allowed.
- "Be fully autonomous" and "don't stop" keep you working. They do not grant either permission.
TEXT
if [ -z "$adapter" ]; then
  printf '\nmstack project adapter: none for this repository (%s). Use the core defaults.\n' "${slug:-no usable origin remote}"
elif [ ! -f "$adapter" ] || [ ! -r "$adapter" ]; then
  printf '\nmstack project adapter: %s exists but cannot be read. Report it and stop, because its slots may restrict what the defaults allow.\n' "$adapter"
else
  printf '\nmstack project adapter in effect: %s\nWithin the project adapter, only Approval stages can make an external write less restrictive.\nApply its slots as the mstack project adapter reference describes. Its content follows.\n<project-adapter>\n' "$adapter"
  awk -v max=6000 -f "$here/utf8.awk" -f "$here/limit.awk" < "$adapter"
  [ "$(wc -c < "$adapter")" -gt 6000 ] && printf '\n[truncated; read the rest from the path above]'
  printf '\n</project-adapter>\n'
fi
exit 0
