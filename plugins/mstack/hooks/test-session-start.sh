#!/bin/sh
# Test for session-start.sh: synthetic SessionStart payloads against scratch
# repositories and an isolated HOME and config directory. Nothing here touches
# the real HOME, a real remote, or the network. The suite runs once under each
# shell it finds (sh, dash, bash) so a bashism shows up as a failure.
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(mktemp -d)
trap 'chmod -R u+rwx "$root" 2>/dev/null; rm -rf "$root"' EXIT
root=$(CDPATH= cd -- "$root" && pwd -P)

export HOME="$root/home" CLAUDE_CONFIG_DIR="$root/home/.claude"
export CODEX_HOME="$root/codex-config"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
unset MSTACK_CONTEXT
mkdir -p "$HOME"
users="$CLAUDE_CONFIG_DIR/mstack/projects"

pass=0
fail=0
ok() { pass=$((pass + 1)); }
bad() { fail=$((fail + 1)); printf 'FAIL  [%s] %s\n        %s\n' "$sh_under_test" "$1" "$2"; }
expect_has() { case $3 in *"$2"*) ok ;; *) bad "$1" "want [$2] in: $(printf '%s' "$3" | head -c 600)" ;; esac; }
expect_lacks() { case $3 in *"$2"*) bad "$1" "did not want [$2] in: $(printf '%s' "$3" | head -c 600)" ;; *) ok ;; esac; }
expect_eq() { if [ "$2" = "$3" ]; then ok; else bad "$1" "want [$2], got [$3]"; fi; }
expect_absent() { if [ -e "$2" ]; then bad "$1" "$2 exists"; else ok; fi; }
# expect_utf8 <name> <file>: the file decodes as strict UTF-8. macOS iconv rejects valid files, so use python3 -I.
expect_utf8() {
  if ! command -v python3 >/dev/null 2>&1; then return 0; fi
  if python3 -I -c 'import sys; open(sys.argv[1], "rb").read().decode("utf-8")' "$2" 2>/dev/null; then ok; else bad "$1" 'not valid UTF-8'; fi
}

esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
payload_for() { printf '{"session_id":"s1","cwd":"%s","hook_event_name":"SessionStart","source":"startup"}' "$(esc "$1")"; }
# run <dir>: the hook with that cwd in its payload, from an unrelated working directory.
run() { (cd "$root" && printf '%s' "$(payload_for "$1")" | "$sh_under_test" "$here/session-start.sh"); }
resolve() { "$sh_under_test" "$here/../skills/mstack/scripts/project-adapter.sh" "$1" "$2" 2>/dev/null; }
record() { printf '%s\t%s' "$1" "$2"; }

# mkrepo <dir> [origin-url]
mkrepo() {
  mkdir -p "$1"
  git -C "$1" init -q -b main
  if [ -n "${2:-}" ]; then git -C "$1" remote add origin "$2"; fi
}
adapter_text() { printf '# Adapter for %s\n\n## Approval stages\n\n- Pushing my own work branch: Proceed.\n\n## Shipping and merge\n\nThe operator merges. Confirm the `%s / required` check.\n' "$1" "$2"; }

suite() {
  cwd_before=$(pwd)

  # --- the limits, with or without an adapter ---
  repo="$root/work-arbitrary-name"
  rm -rf "$repo" "$users"
  mkrepo "$repo" https://github.com/example-org/example-service.git
  out=$(run "$repo"); st=$?
  expect_eq 'exit status 0' 0 "$st"
  expect_has 'ticket updates and team chat proceed by default' 'Update the task ticket and send team chat messages without separate approval unless the operator, repository, or project adapter requires it.' "$out"
  expect_has 'PR writes and ticket creation still need approval' 'Push, open or change a PR, create a ticket, comment on a PR, reply to a review, or request a review only after the operator approves' "$out"
  expect_lacks 'no obsolete approval rule for ticket updates and team chat' 'update a ticket, send a message, or comment where others see it only after' "$out"
  expect_has 'limit: hard to reverse only on request' 'Merge, force-push anything but your own work branch with `--force-with-lease`, push a shared branch, deploy, release, or delete remote data only when the operator explicitly asks' "$out"
  expect_has 'limit: autonomy grants nothing' '"Be fully autonomous" and "don'"'"'t stop" keep you working. They do not grant either permission.' "$out"
  expect_has 'no adapter says so and names the project' 'project adapter: none for this repository (github.com/example-org/example-service)' "$out"
  expect_lacks 'nothing about a gate' 'hook asks' "$out"
  expect_lacks 'nothing about an allow list' 'allows without a request' "$out"

  # --- user-path adapter ---
  mkdir -p "$users/example-org/example-service"
  adapter_text example-org/example-service zebra-17 > "$users/example-org/example-service/project.md"
  out=$(run "$repo")
  expect_has 'user-path adapter is in effect' "project adapter in effect: $users/example-org/example-service/project.md" "$out"
  expect_has 'user-path adapter content is carried' 'zebra-17 / required' "$out"
  expect_has 'user-path adapter is fenced' '<project-adapter>' "$out"
  adapter_intro=$(printf '%s\n' "$out" | sed '/^<project-adapter>$/,$d')
  expect_has 'approval restriction precedes the adapter body' 'Within the project adapter, only Approval stages can make an external write less restrictive.' "$adapter_intro"

  # --- repository adapter wins ---
  mkdir -p "$repo/.agents/mstack"
  adapter_text example-org/example-service repo-file-9 > "$repo/.agents/mstack/project.md"
  out=$(run "$repo")
  expect_has 'repository adapter is in effect' "project adapter in effect: $repo/.agents/mstack/project.md" "$out"
  expect_has 'repository adapter content is carried' 'repo-file-9 / required' "$out"
  expect_lacks 'user-path adapter is ignored when both exist' 'zebra-17' "$out"
  rm -rf "$repo/.agents"

  # --- a subdirectory of the repository ---
  mkdir -p "$repo/sub/dir"
  out=$(run "$repo/sub/dir")
  expect_has 'cwd in a subdirectory finds the same adapter' 'zebra-17 / required' "$out"

  # --- the origin URL forms of project-adapter.md ---
  for u in https://github.com/example-org/example-service.git \
           https://github.com/example-org/example-service \
           https://github.com/example-org/example-service/ \
           https://user:tok@github.com/example-org/example-service.git \
           git@github.com:example-org/example-service.git \
           github.com:example-org/example-service \
           ssh://git@github.com:2222/example-org/example-service.git; do
    git -C "$repo" remote set-url origin "$u"
    out=$(run "$repo")
    expect_has "origin $u" 'zebra-17 / required' "$out"
  done

  # --- no origin, one component, three components, escapes, local paths: no user-path adapter ---
  git -C "$repo" remote remove origin
  out=$(run "$repo")
  expect_has 'no origin: no adapter and says why' 'none for this repository (no usable origin remote)' "$out"
  expect_lacks 'no origin: user-path adapter not read' 'zebra-17' "$out"
  git -C "$repo" remote add origin https://github.com/example-org/example-service.git
  for u in https://github.com/example-service.git git@github.com:example-service.git \
           https://github.com/example-org/sub/example-service.git \
           https://github.com/example-org/../example-org/example-service.git \
           https://github.com/../example-service.git \
           https://github.com/./example-service.git \
           https://github.com//example-service.git \
           file:///example-org/example-service.git \
           /srv/example-org/example-service.git ../example-org/example-service.git; do
    git -C "$repo" remote set-url origin "$u"
    out=$(run "$repo")
    expect_has "origin $u names no project" 'none for this repository' "$out"
    expect_lacks "origin $u reads no adapter" 'zebra-17' "$out"
  done
  # A URL with a traversal must not reach an adapter that sits where the traversal points.
  mkdir -p "$users/escape"
  adapter_text escape escape-adapter > "$users/escape/project.md"
  git -C "$repo" remote set-url origin 'https://github.com/../escape.git'
  out=$(run "$repo")
  expect_lacks 'traversal does not reach a file outside projects/<owner>/<repo>' 'escape-adapter' "$out"
  rm -rf "$users/escape"
  git -C "$repo" remote set-url origin https://github.com/example-org/example-service.git

  # --- length limit: a long Korean adapter is cut on a character boundary ---
  {
    printf '# Adapter for example-org/example-service\n\n## Shipping and merge\n\n'
    i=0
    while [ "$i" -lt 400 ]; do printf '운영자가 병합한다. 병합 전에 필수 점검이 통과했는지 확인한다. 줄 %s\n' "$i"; i=$((i + 1)); done
  } > "$users/example-org/example-service/project.md"
  out=$(run "$repo")
  expect_has 'long adapter is marked truncated' '[truncated; read the rest from the path above]' "$out"
  expect_has 'long adapter keeps the closing fence' '</project-adapter>' "$out"
  body=$(printf '%s\n' "$out" | awk '/^<project-adapter>$/{f=1; next} /^<\/project-adapter>$/{f=0} f')
  n=$(printf '%s' "$body" | wc -c | tr -d ' ')
  [ "$n" -le 6100 ] && ok || bad 'long adapter body stays near the cap' "bytes: $n"
  printf '%s' "$out" > "$root/long.out"
  expect_utf8 'long adapter output is valid UTF-8' "$root/long.out"
  # Every cut position inside a 3-byte character gives whole characters only.
  k=0
  while [ "$k" -lt 3 ]; do
    {
      printf '# Adapter\n\n'
      j=0; while [ "$j" -lt "$k" ]; do printf 'a'; j=$((j + 1)); done
      j=0; while [ "$j" -lt 2500 ]; do printf '한'; j=$((j + 1)); done
    } > "$users/example-org/example-service/project.md"
    out=$(run "$repo")
    printf '%s' "$out" > "$root/cut.out"
    expect_utf8 "cut at offset $k is valid UTF-8" "$root/cut.out"
    k=$((k + 1))
  done
  # An adapter of exactly 6000 bytes is complete, one byte more is truncated.
  { printf '# A\n'; awk 'BEGIN { for (i = 0; i < 5996; i++) printf "x" }'; } > "$users/example-org/example-service/project.md"
  out=$(run "$repo")
  expect_lacks '6000 bytes is not truncated' '[truncated' "$out"
  { printf '# A\n'; awk 'BEGIN { for (i = 0; i < 5997; i++) printf "x" }'; } > "$users/example-org/example-service/project.md"
  out=$(run "$repo")
  expect_has '6001 bytes is truncated' '[truncated' "$out"
  # Invalid UTF-8 in the file never reaches the context.
  printf '# A\n\200\377 bad bytes\n' > "$users/example-org/example-service/project.md"
  out=$(run "$repo")
  printf '%s' "$out" > "$root/bad.out"
  expect_utf8 'invalid bytes in the adapter are scrubbed' "$root/bad.out"
  rm -f "$users/example-org/example-service/project.md"

  # --- an adapter that exists but cannot be read ---
  if [ "$(id -u)" != 0 ]; then
    adapter_text example-org/example-service zebra-17 > "$users/example-org/example-service/project.md"
    chmod 000 "$users/example-org/example-service/project.md"
    out=$(run "$repo"); st=$?
    expect_eq 'unreadable adapter still exits 0' 0 "$st"
    expect_has 'unreadable adapter is reported' "$users/example-org/example-service/project.md exists but cannot be read" "$out"
    expect_has 'unreadable adapter: report it and stop, as Lookup says' 'Report it and stop, because its slots may restrict what the defaults allow.' "$out"
    expect_lacks 'unreadable adapter: not narrowed to external writes' 'before any external write' "$out"
    chmod 644 "$users/example-org/example-service/project.md"
  fi
  rm -f "$users/example-org/example-service/project.md"

  # --- a dangling symlink at the repository adapter path is an unreadable adapter, with no fallback ---
  adapter_text example-org/example-service zebra-17 > "$users/example-org/example-service/project.md"
  mkdir -p "$repo/.agents/mstack"
  ln -s "$root/target-missing" "$repo/.agents/mstack/project.md"
  out=$(run "$repo"); st=$?
  expect_eq 'dangling repository adapter exits 0' 0 "$st"
  expect_has 'dangling repository adapter is reported at the repository path' "$repo/.agents/mstack/project.md exists but cannot be read" "$out"
  expect_has 'dangling repository adapter: report it and stop' 'Report it and stop, because its slots may restrict what the defaults allow.' "$out"
  expect_lacks 'dangling repository adapter does not fall back to the user path' 'zebra-17' "$out"
  rm -rf "$repo/.agents"
  # and a dangling symlink at the user path, with no repository adapter
  rm -f "$users/example-org/example-service/project.md"
  ln -s "$root/target-missing" "$users/example-org/example-service/project.md"
  out=$(run "$repo")
  expect_has 'dangling user-path adapter is reported' "$users/example-org/example-service/project.md exists but cannot be read" "$out"
  rm -f "$users/example-org/example-service/project.md"

  # --- not a repository, empty or broken input ---
  plain="$root/not-a-repo"
  mkdir -p "$plain"
  out=$(run "$plain"); st=$?
  expect_eq 'outside a repository exits 0' 0 "$st"
  expect_eq 'outside a repository prints nothing' '' "$out"
  out=$(cd "$repo" && printf '' | "$sh_under_test" "$here/session-start.sh"); st=$?
  expect_eq 'empty payload exits 0' 0 "$st"
  expect_has 'empty payload falls back to the working directory' 'mstack external writes' "$out"
  out=$(cd "$repo" && printf '{"cwd": broken' | "$sh_under_test" "$here/session-start.sh"); st=$?
  expect_eq 'broken payload exits 0' 0 "$st"
  expect_has 'broken payload falls back to the working directory' 'mstack external writes' "$out"
  out=$(cd "$root" && printf '{"cwd":"/nonexistent/dir/for/test"}' | "$sh_under_test" "$here/session-start.sh"); st=$?
  expect_eq 'missing cwd exits 0' 0 "$st"
  expect_eq 'missing cwd prints nothing' '' "$out"
  out=$(MSTACK_CONTEXT=off run "$repo")
  expect_eq 'MSTACK_CONTEXT=off prints nothing' '' "$out"
  out=$(cd "$repo" && printf '%s' "$(payload_for "$repo")" | PATH="$root/empty-path" "$sh_under_test" "$here/session-start.sh" 2>/dev/null); st=$?
  expect_eq 'no git or awk exits 0' 0 "$st"
  expect_eq 'no git or awk prints nothing' '' "$out"
  # \u escapes in cwd decode to UTF-8.
  uni="$root/한글-repo"
  mkrepo "$uni" https://github.com/example-org/example-service.git
  out=$(cd "$root" && printf '{"cwd":"%s/\\ud55c\\uae00-repo"}' "$root" | "$sh_under_test" "$here/session-start.sh")
  expect_has 'cwd with \u escapes resolves' 'mstack external writes' "$out"

  # --- nothing in a path or URL is executed ---
  rm -f "$root"/marker*
  odd="$root/we;ird \$(touch $root/marker1) \`touch $root/marker2\` 'q\"uote' &touch marker7 d"
  mkrepo "$odd" 'https://github.com/example-org/$(touch '"$root"'/marker3)'
  out=$(run "$odd")
  expect_has 'special characters in cwd: context still produced' 'mstack external writes' "$out"
  expect_has 'special characters in the URL name no project' 'none for this repository' "$out"
  mkdir -p "$odd/.agents/mstack"
  adapter_text example-org/example-service odd-path-adapter > "$odd/.agents/mstack/project.md"
  out=$(run "$odd")
  expect_has 'special characters in the adapter path: adapter carried' 'odd-path-adapter / required' "$out"
  expect_has 'special characters in the adapter path: path shown' "$odd/.agents/mstack/project.md" "$out"
  for u in 'https://github.com/example-org/x;touch$IFS'"$root"'/marker4' \
           'https://github.com/`touch '"$root"'/marker5`/x' \
           "git@github.com:example-org/'\$(touch $root/marker6)'.git" \
           'https://github.com/example org/example-service.git' \
           'https://github.com/example-org/example-service";touch '"$root"'/marker8;".git'; do
    git -C "$odd" remote set-url origin "$u"
    out=$(run "$odd")
    expect_has 'hostile origin URL names no project' 'odd-path-adapter / required' "$out"
  done
  # And with a user-path adapter at the literal injected location, nothing is read or run.
  rm -rf "$odd/.agents"
  git -C "$odd" remote set-url origin 'https://github.com/example-org/x;touch$IFS'"$root"'/marker4'
  out=$(run "$odd")
  expect_has 'hostile URL without a repository adapter: none' 'none for this repository' "$out"
  for m in marker1 marker2 marker3 marker4 marker5 marker6 marker7 marker8; do expect_absent "no command ran ($m)" "$root/$m"; done
  expect_absent 'no command ran in the working directory' "$root/marker"
  rm -rf "$odd" "$uni"
  cd "$cwd_before" || exit 1
}

shared_suite() {
  project=git.example/Example/Widget
  repo="$root/shared-worktree"
  shared="$HOME/.agents/mstack/projects/$project/project.md"
  legacy="$users/Example/Widget/project.md"
  peer="$CODEX_HOME/mstack/projects/Example/Widget/project.md"
  overrides="$users/$project/overrides.md"
  approval="$users/$project/approval.md"
  rm -rf "$repo" "$HOME/.agents" "$users" "$CODEX_HOME"
  mkrepo "$repo" https://GIT.Example/Example/Widget.git
  mkdir -p "${shared%/*}" "${legacy%/*}" "${peer%/*}" "${approval%/*}"
  adapter_text Example/Widget peer-legacy > "$peer"

  out=$(resolve claude "$repo")
  expect_has 'peer legacy gets a path-only diagnostic' "$(record peer "$peer")" "$out"
  expect_lacks 'peer legacy path never becomes active' "$(printf 'active\t')" "$out"
  out=$(run "$repo")
  expect_has 'hook identifies the peer-only legacy path' "$peer" "$out"
  expect_lacks 'hook never reads peer legacy content' 'peer-legacy / required' "$out"
  out=$(resolve codex "$repo")
  expect_has 'Codex resolves its configured legacy path' "$(record legacy "$peer")" "$out"
  expect_has 'Codex selects its own legacy adapter' "$(record active legacy)" "$out"

  printf '# Shared\n\n## Verification surface\n\nshared-verify\n\n## Harness\n\nshared-harness\n' > "$shared"
  printf '## Verification surface\n\nclaude-verify\n' > "$overrides"
  printf '## Approval stages\n\nclaude-policy\n' > "$approval"
  out=$(run "$repo")
  expect_has 'shared adapter is injected' "project adapter in effect: $shared" "$out"
  expect_has 'unrelated shared slots are injected' 'shared-harness' "$out"
  expect_has 'runtime verification override is injected' 'claude-verify' "$out"
  expect_has 'runtime approval is injected' 'claude-policy' "$out"
  expect_has 'hook states per-slot override precedence' 'replace the whole matching shared slots' "$out"
  expect_lacks 'shared adapter makes the peer diagnostic irrelevant' "$peer" "$out"
  cp "$shared" "$root/shared-normal.md"
  { cat "$root/shared-normal.md"; awk 'BEGIN { for (i = 0; i < 3000; i++) printf "한" }'; } > "$shared"
  out=$(run "$repo")
  body=$(printf '%s\n' "$out" | awk '/^<project-adapter[^>]*>$/{f=1; next} /^<\/project-adapter[^>]*>$/{f=0} f')
  n=$(printf '%s' "$body" | wc -c | tr -d ' ')
  [ "$n" -le 6200 ] && ok || bad 'adapter files share one context cap' "bytes: $n"
  expect_has 'approval remains visibly marked when the shared file consumes the cap' '</project-adapter-approval>' "$out"
  expect_lacks 'approval content respects the aggregate cap' 'claude-policy' "$out"
  printf '%s' "$out" > "$root/split-cap.out"
  expect_utf8 'aggregate cap respects UTF-8 boundaries' "$root/split-cap.out"
  mv "$root/shared-normal.md" "$shared"
  rm -f "$peer"
  out=$(resolve codex "$repo")
  expect_has 'Codex also selects shared operational policy' "$(record active shared)" "$out"
  expect_lacks 'Codex cannot select Claude approval' "$(printf '\napproval\t')" "$out"
  expect_lacks 'Codex cannot select Claude overrides' "$(printf '\noverrides\t')" "$out"
  out=$(resolve claude "$repo")
  expect_has 'HTTPS canonicalizes the host, preserving repository case' "$(record project "$project")" "$out"
  for url in git@GIT.Example:Example/Widget.git ssh://git@GIT.Example:22/Example/Widget.git https://GIT.Example:443/Example/Widget.git; do
    git -C "$repo" remote set-url origin "$url"
    out=$(resolve claude "$repo")
    expect_has 'SSH forms resolve the same canonical identity' "$(record project "$project")" "$out"
  done
  for url in 'file:///Example/Widget.git' ':Example/Widget.git' 'ftp://git.example/Example/Widget.git' \
             'https://git.example/Example/Widget%2fgit.git' 'https://git.example/Example/Widget.git?secret=fake' \
             'ssh://git@git.example:2222/Example/Widget.git' 'https://git.example:22/Example/Widget.git'; do
    git -C "$repo" remote set-url origin "$url"
    out=$(resolve claude "$repo")
    expect_lacks 'unsupported origin has no canonical project' "$(printf 'project\t')" "$out"
    expect_lacks 'unsupported origin never selects shared adapter' "$(record active shared)" "$out"
    expect_lacks 'resolver suppresses raw origin' "$url" "$out"
  done
  git -C "$repo" remote set-url origin https://git.example/Example/Widget.git

  adapter_text Example/Widget claude-legacy > "$legacy"
  out=$(run "$repo")
  expect_has 'active legacy retains its approval and operational slots' 'claude-legacy / required' "$out"
  expect_lacks 'shared is dormant beside an active legacy file' 'shared-harness' "$out"
  expect_lacks 'local approval is dormant beside an active legacy file' 'claude-policy' "$out"
  git -C "$repo" remote set-url origin ssh://git@git.example:2222/Example/Widget.git
  out=$(resolve claude "$repo")
  expect_has 'non-default port still supports current legacy lookup' "$(record active legacy)" "$out"
  git -C "$repo" remote set-url origin https://git.example/Example/Widget.git
  mkdir -p "$repo/.agents/mstack"
  adapter_text Example/Widget repo-top > "$repo/.agents/mstack/project.md"
  out=$(run "$repo")
  expect_has 'repo file outranks both user paths' 'repo-top / required' "$out"
  expect_lacks 'legacy file stays dormant beside a repo file' 'claude-legacy / required' "$out"
  expect_lacks 'local approval stays dormant beside a repo file' 'claude-policy' "$out"
  rm -rf "$repo/.agents" "$legacy"

  printf '### aPpRoVaL\t  stages ###\n\nshared-invalid\n' > "$shared"
  out=$(run "$repo")
  expect_has 'shared approval heading fails closed' 'Report it and stop' "$out"
  expect_lacks 'shared approval bytes are excluded' 'shared-invalid' "$out"
  expect_lacks 'no local approval with invalid shared' 'claude-policy' "$out"
  printf '> ## Approval stages\n> quoted-approval\n' > "$shared"
  out=$(run "$repo")
  expect_has 'quoted approval heading fails closed' 'Report it and stop' "$out"
  expect_lacks 'quoted approval bytes are excluded' 'quoted-approval' "$out"
  printf '## Harness\n\nshared-harness\n' > "$shared"
  printf 'Approval stages\n---------------\n\noverrides-invalid\n' > "$overrides"
  out=$(run "$repo")
  expect_has 'approval in an override fails closed' 'Report it and stop' "$out"
  expect_lacks 'rejected override bytes are excluded' 'overrides-invalid' "$out"
  printf '## Verification surface\n\nclaude-verify\n' > "$overrides"
  printf '## Approval stages\n\napproval-invalid\n\n## Harness\n\nother slot\n' > "$approval"
  out=$(run "$repo")
  expect_has 'approval with an additional slot fails closed' 'Report it and stop' "$out"
  expect_lacks 'rejected approval bytes are excluded' 'approval-invalid' "$out"
  expect_lacks 'no shared policy presented as active on runtime error' 'project adapter in effect' "$out"
  printf '## Approval stages\n' > "$approval"
  out=$(run "$repo")
  expect_has 'empty approval is malformed' 'Report it and stop' "$out"

  mkdir -p "$CODEX_HOME/mstack/projects/$project"
  printf '## Approval stages\n\npeer-private-approval\n' > "$CODEX_HOME/mstack/projects/$project/approval.md"
  rm -f "$approval"
  ln -s "$CODEX_HOME/mstack/projects/$project/approval.md" "$approval"
  out=$(run "$repo")
  expect_has 'symlink approval fails closed' 'Report it and stop' "$out"
  expect_lacks 'symlink approval bytes are excluded' 'peer-private-approval' "$out"
  rm -rf "${approval%/*}"
  ln -s "$CODEX_HOME/mstack/projects/$project" "${approval%/*}"
  out=$(run "$repo")
  expect_has 'symlink approval parent fails closed' 'Report it and stop' "$out"
  expect_lacks 'symlink approval parent bytes are excluded' 'peer-private-approval' "$out"
  out=$(CLAUDE_CONFIG_DIR="$CODEX_HOME" run "$repo")
  expect_has 'coincident runtime config directories fail closed' 'Report it and stop' "$out"
  expect_lacks 'coincident config dirs do not expose approval' 'peer-private-approval' "$out"
}

mkdir -p "$root/empty-path"
ran=0
for s in sh dash bash; do
  p=$(command -v "$s" 2>/dev/null) || continue
  sh_under_test=$p
  ran=$((ran + 1))
  suite
  shared_suite
done
[ "$ran" -gt 0 ] || { echo 'no shell found'; exit 1; }
printf 'session-start: %s passed, %s failed (shells run: %s)\n' "$pass" "$fail" "$ran"
[ "$fail" -eq 0 ]
