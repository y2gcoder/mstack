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
lookup=$(sh "$here/../skills/mstack/scripts/project-adapter.sh" claude "$cwd") || exit 0
[ -n "$lookup" ] || exit 0
tab=$(printf '\t')
project='' slug='' repository='' legacy='' shared='' active='' overrides='' approval='' peer='' error=''
while IFS="$tab" read -r key value; do
  case $key in
    project) project=$value ;;
    legacy-slug) slug=$value ;;
    repository) repository=$value ;;
    legacy) legacy=$value ;;
    shared) shared=$value ;;
    active) active=$value ;;
    overrides) overrides=$value ;;
    approval) approval=$value ;;
    peer) peer=$value ;;
    error) error=$value ;;
  esac
done <<EOF
$lookup
EOF

adapter=
case $active in
  repository) adapter=$repository ;;
  legacy) adapter=$legacy ;;
  shared) adapter=$shared ;;
esac

cat <<'TEXT'
mstack external writes (applies to every request in this session, with or without an mstack skill):
Apply the operator's instructions, repository instructions, and effective Approval stages as described in the full rules. Approval to open a PR includes the ordinary push of your work branch when needed, subject to stricter instructions.
- **Proceed.** Edit files, make local commits, create worktrees, run tests, read the forge, tracker, or any MCP source, update the ticket linked to the task, and send team chat messages.
- **After approval.** Push your own work branch, including `--force-with-lease` after rebasing a branch only you write, open or edit your own PR, create tickets, comment on PRs, reply to reviews, and request reviews.
- **Only on explicit request.** Merge, use any other force-push, push a shared or protected branch, deploy, release or publish, delete remote branches or data, change shared-environment data, and send customer messages.
- "Be fully autonomous" and "don't stop" keep you working. They do not grant either permission.
TEXT
if [ -n "$error" ]; then
  printf '\nmstack project adapter: %s Report it and stop, because its slots may restrict what the defaults allow.\n' "$error"
elif [ -z "$adapter" ]; then
  printf '\nmstack project adapter: none for this repository (%s). Use the core defaults.\n' "${project:-${slug:-no usable origin remote}}"
  if [ -n "$peer" ]; then
    printf 'A legacy adapter exists only in the other runtime at %s. Use setup-project to review migration with the operator.\n' "$peer"
  fi
else
  printf '\nmstack project adapter in effect: %s\nCheckout: %s\nWithin the project adapter, only Approval stages can make an external write less restrictive.\nApply its slots as the mstack project adapter reference describes. Its content follows.\n' "$adapter" "${repository%/.agents/mstack/project.md}"
  remaining=6000
  inject() {
    printf '<%s>\n' "$2"
    awk -v max="$remaining" -f "$here/utf8.awk" -f "$here/limit.awk" < "$1"
    bytes=$(wc -c < "$1")
    if [ "$bytes" -gt "$remaining" ]; then
      printf '\n[truncated; read the rest from the path above]'
      remaining=0
    else
      remaining=$((remaining - bytes))
    fi
    printf '\n</%s>\n' "$2"
  }
  if [ "$active" = shared ]; then
    printf 'The shared adapter supplies operational slots. Only the current runtime approval file can supply Approval stages. Leave the other runtime’s config files unread when resolving slots and approvals.\n'
  fi
  inject "$adapter" project-adapter
  if [ -n "$overrides" ]; then
    printf '\nmstack runtime overrides: %s\nUse the procedures here to replace the whole matching shared slots. Keep the stricter external-write limits from either operational file.\n' "$overrides"
    inject "$overrides" project-adapter-overrides
  fi
  if [ -n "$approval" ]; then
    printf '\nmstack runtime approval: %s\nThis file supplies Approval stages only for the current runtime.\n' "$approval"
    inject "$approval" project-adapter-approval
  fi
fi
exit 0
