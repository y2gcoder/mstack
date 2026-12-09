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
- Update the task ticket and send team chat messages without separate approval unless the operator, repository, or project adapter requires it.
- Push, open or change a PR, create a ticket, comment on a PR, reply to a review, or request a review only after the operator approves that action, or when the operator's instructions, the repository's instructions, or the project adapter's Approval stages slot already allow it. An explicit request to open a PR also approves the ordinary push of your work branch to the PR’s head repository when needed, subject to stricter project instructions.
- Merge, force-push anything but your own work branch with `--force-with-lease`, push a shared branch, deploy, release, or delete remote data only when the operator explicitly asks for that operation, or when one of those sources names that operation as allowed.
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
