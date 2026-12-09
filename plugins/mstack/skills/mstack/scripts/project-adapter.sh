#!/bin/sh
# Resolve an adapter without reading peer contents or printing the raw origin.
# Output is key<TAB>value. Candidate paths may be absent on disk. An active
# source and its optional supplements are emitted only after validation.
case $#:${1-} in
  2:codex|2:claude) ;;
  *) printf 'usage: %s codex|claude <cwd>\n' "$0" >&2; exit 2 ;;
esac

LC_ALL=C; export LC_ALL
root=$(git -C "$2" rev-parse --show-toplevel 2>/dev/null) || exit 0
codex_config=${CODEX_HOME:-$HOME/.codex}
claude_config=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
case $1 in
  codex) config=$codex_config; peer_config=$claude_config ;;
  claude) config=$claude_config; peer_config=$codex_config ;;
esac

emit() { printf '%s\t%s\n' "$1" "$2"; }
exists() { [ -e "$1" ] || [ -L "$1" ]; }
readable() { [ -f "$1" ] && [ -r "$1" ]; }
tab=$(printf '\t')
newline='
'
case $root$HOME$config$peer_config in
  *"$tab"*|*"$newline"*) emit error 'An adapter lookup path contains a tab or newline.'; exit 0 ;;
esac

url=$(git -C "$root" remote get-url origin 2>/dev/null)
# Retain the old hook's two-component lookup for existing local adapters.
case $url in
  *"$newline"*|file://*) slug= ;;
  *://*) slug=$(printf '%s' "$url" | sed -E 's#^[^:/]+://([^@/]*@)?[^/]*/##; s#/+$##; s#\.git$##') ;;
  *:*) slug=$(printf '%s' "$url" | sed -E 's#^([^@:/]*@)?[^:/]*:##; s#/+$##; s#\.git$##') ;;
  *) slug= ;;
esac
case $slug in
  */*/*|*..*|./*|*/.|*[!A-Za-z0-9._/-]*|/*|*/) slug= ;;
  */*) ;;
  *) slug= ;;
esac

repository=$root/.agents/mstack/project.md
legacy='' shared='' overrides='' approval='' scoped=''
emit repository "$repository"
if [ -n "$slug" ]; then
  legacy=$config/mstack/projects/$slug/project.md
  emit legacy-slug "$slug"
  emit legacy "$legacy"

  # Only supported network URL schemes and host-qualified SCP forms get a
  # shared identity. A non-default port can name a separate Git server.
  case $url in
    *://*)
      scheme=$(printf '%s' "${url%%://*}" | tr '[:upper:]' '[:lower:]')
      endpoint=$(printf '%s\n' "$url" | sed -nE 's#^[^:/]+://([^@/]*@)?([A-Za-z0-9.-]+(:[0-9]+)?)/.*$#\2#p')
      case $scheme:$endpoint in
        http:*:80|https:*:443|ssh:*:22|git:*:9418) host=${endpoint%:*} ;;
        *:*:*) host= ;;
        http:*|https:*|ssh:*|git:*) host=$endpoint ;;
        *) host= ;;
      esac
      ;;
    *) host=$(printf '%s\n' "$url" | sed -nE 's#^([^@:/]+@)?([A-Za-z0-9.-]+):[^/].*$#\2#p') ;;
  esac
  host=$(printf '%s' "${host%.}" | tr '[:upper:]' '[:lower:]')
  case $host in
    ''|.*|*-.*|*.-*|*..*|*-|-*) ;;
    *)
      project=$host/$slug
      shared=$HOME/.agents/mstack/projects/$project/project.md
      scoped=mstack/projects/$project
      overrides=$config/$scoped/overrides.md
      approval=$config/$scoped/approval.md
      emit project "$project"
      emit shared "$shared"
      emit overrides-candidate "$overrides"
      emit approval-candidate "$approval"
      ;;
  esac
fi

if exists "$repository"; then
  source=repository; path=$repository
elif [ -n "$legacy" ] && exists "$legacy"; then
  source=legacy; path=$legacy
elif [ -n "$shared" ] && exists "$shared"; then
  source=shared; path=$shared
else
  if [ -n "$slug" ]; then
    peer=$peer_config/mstack/projects/$slug/project.md
    if exists "$peer"; then emit peer "$peer"; fi
  fi
  exit 0
fi
if ! readable "$path"; then
  emit error "$path exists but cannot be read."
  exit 0
fi

# Detect ATX and setext Approval stages headings conservatively, including
# case/spacing variants. Approval files have one canonical H2 with a body.
valid_markdown() {
  awk -v kind="$1" '
    function content(text) {
      while (sub(/^[ \t]*(>[ \t]?|([-+*]|[0-9]+[.)])[ \t]+)/, "", text)) {}
      return text
    }
    function title(text) {
      gsub(/[`*_]/, "", text)
      gsub(/[ \t]+/, " ", text)
      sub(/^[ ]/, "", text)
      sub(/[ ]$/, "", text)
      return tolower(text)
    }
    {
      sub(/\r$/, "")
      if (NR == 1) sub(/^\357\273\277/, "")
      if (kind == "approval") {
        if ($0 ~ /^[ \t]*$/) next
        if (!started) {
          if ($0 !~ /^## Approval stages[ \t]*$/) invalid = 1
          started = 1
          next
        }
        if (content($0) ~ /^[ \t]*(##?([ \t]|$)|=+[ \t]*$|-+[ \t]*$)/) invalid = 1
        else body = 1
        next
      }
      line = content($0)
      heading = line
      if (sub(/^[ \t]*#+[ \t]*/, "", heading)) {
        sub(/[ \t]*#+[ \t]*$/, "", heading)
        if (title(heading) == "approval stages") invalid = 1
      }
      if (line ~ /^[ \t]*(=+|-+)[ \t]*$/ && title(previous) == "approval stages") invalid = 1
      previous = line
    }
    END { if (invalid || (kind == "approval" && !body)) exit 1 }
  ' < "$2"
}

if [ "$source" = shared ]; then
  if ! valid_markdown shared "$path"; then
    emit error "$path cannot be validated as operational policy without an Approval stages heading."
    exit 0
  fi

  # Symlinks inside the runtime config tree can alias the peer runtime's
  # policy. Compare physical runtime roots too, including env overrides.
  runtime_local() {
    [ ! -L "$1" ] || return 1
    dir=${1%/*}
    tail=$scoped
    while [ -n "$tail" ]; do
      [ ! -L "$dir" ] || return 1
      dir=${dir%/*}
      case $tail in */*) tail=${tail%/*} ;; *) tail= ;; esac
    done
    real_config=$(CDPATH='' cd -P -- "$config" 2>/dev/null && pwd -P) || return 1
    real_peer=$(CDPATH='' cd -P -- "$peer_config" 2>/dev/null && pwd -P)
    [ "$real_config" != "$real_peer" ]
  }
  valid_overrides='' valid_approval=''
  for supplement in "$overrides" "$approval"; do
    exists "$supplement" || continue
    name=${supplement##*/}; name=${name%.md}
    if ! readable "$supplement" || ! runtime_local "$supplement"; then
      emit error "$supplement is unreadable or is not isolated to the current runtime."
      exit 0
    fi
    if ! valid_markdown "$name" "$supplement"; then
      emit error "$supplement has invalid Markdown for the $name file."
      exit 0
    fi
    case $name in
      overrides) valid_overrides=$supplement ;;
      approval) valid_approval=$supplement ;;
    esac
  done
fi

emit active "$source"
if [ "$source" = shared ]; then
  if [ -n "$valid_overrides" ]; then emit overrides "$valid_overrides"; fi
  if [ -n "$valid_approval" ]; then emit approval "$valid_approval"; fi
fi
