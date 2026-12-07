#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: wt.sh new NAME [--issue N] [--base REVISION]
       wt.sh ls
       wt.sh rm NAME
       wt.sh gc --merged [--confirm NAME]
USAGE
}

fail() {
  printf 'wt.sh: %s\n' "$*" >&2
  exit 1
}

valid_component() {
  [[ "$1" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]
}

repo_directory() {
  local url remote_path authority host owner repo component
  url=$(git config --get remote.origin.url) || fail "origin remote is required"
  case "$url" in
    *://*/*)
      url=${url#*://}
      authority=${url%%/*}
      remote_path=${url#*/}
      ;;
    *:*)
      authority=${url%%:*}
      remote_path=${url#*:}
      ;;
    *) fail "origin must identify host/owner/repo" ;;
  esac
  host=${authority##*@}
  host=${host%%:*}
  owner=${remote_path%%/*}
  repo=${remote_path#*/}
  repo=${repo%.git}
  if [[ "$remote_path" != */* ]] || ! valid_component "$host" ||
    ! valid_component "$owner" || ! valid_component "$repo"; then
    fail "origin must identify host/owner/repo"
  fi

  if [[ "$action" == new ]]; then mkdir -p -- "$root"; fi
  if [[ -d "$root" ]]; then root=$(cd -P -- "$root" && pwd); fi
  directory=$root
  for component in "$host" "$owner" "$repo"; do
    directory=$directory/$component
    [[ ! -L "$directory" ]] || fail "worktree directory is a symlink: $directory"
    if [[ "$action" == new ]]; then mkdir -p -- "$directory"; fi
  done
  default_prefix=$owner
  origin_repository=$host/$owner/$repo
}

new_worktree() {
  local name=${1:-} base=origin/main issue='' prefix branch path start
  valid_component "$name" || fail "expected a valid worktree name"
  shift
  while (( $# )); do
    case "$1" in
      --base) [[ -n "${2:-}" ]] || fail "--base needs a revision"; base=$2 ;;
      --issue)
        [[ "${2:-}" =~ ^[1-9][0-9]*$ ]] || fail "--issue needs a positive issue number"
        issue=$2
        ;;
      *) fail "unknown new option: $1" ;;
    esac
    shift 2
  done
  prefix=$(git config --get mstack.branchPrefix || printf '%s' "$default_prefix")
  [[ -n "$prefix" ]] || fail "mstack.branchPrefix is empty"
  branch=$prefix/$name
  git check-ref-format --branch "$branch" >/dev/null || fail "invalid branch: $branch"
  path=$directory/$name
  [[ ! -e "$path" && ! -L "$path" ]] || fail "worktree path already exists: $path"

  if [[ "$base" == origin/* ]] && git check-ref-format "refs/heads/${base#origin/}"; then
    git fetch --no-tags origin "+refs/heads/${base#origin/}:refs/remotes/$base" >&2
  else
    git fetch origin >&2
  fi
  start=$(git rev-parse --verify --end-of-options "$base^{commit}") || fail "invalid base: $base"
  git worktree add -b "$branch" "$path" "$start" >&2
  git config --local "branch.$branch.mstackParent" "$base"
  git config --local "branch.$branch.mstackStart" "$start"
  if [[ -n "$issue" ]]; then git config --local "branch.$branch.mstackIssue" "$issue"; fi

  if [[ -f "$path/mise.toml" ]] && ! (cd -- "$path" && mise trust >&2); then
    fail "mise trust failed in $path; worktree $branch is available for recovery"
  fi
  printf '%s\n' "$path"
}

managed_worktrees() {
  local entry path='' branch relative
  while IFS= read -r -d '' entry; do
    case "$entry" in
      'worktree '*) path=${entry#worktree } ;;
      'branch refs/heads/'*)
        [[ "$path" == "$directory/"* ]] || continue
        relative=${path#"$directory/"}
        valid_component "$relative" || continue
        branch=${entry#branch refs/heads/}
        git config --local --get "branch.$branch.mstackParent" >/dev/null || continue
        printf '%s\0' "$path"
        ;;
    esac
  done < <(git worktree list --porcelain -z)
}

read_worktree() {
  local path=$1 git_dir changes
  [[ -d "$path" && ! -L "$path" ]] || return 1
  git_dir=$(git -C "$path" rev-parse --path-format=absolute --git-common-dir) || return 1
  [[ "$git_dir" == "$common_dir" ]] || return 1
  branch=$(git -C "$path" symbolic-ref --quiet --short HEAD) || return 1
  tip=$(git -C "$path" rev-parse --verify HEAD) || return 1
  start=$(git config --local --get "branch.$branch.mstackStart") || return 1
  changes=$(git -C "$path" status --porcelain --untracked-files=all) || return 1
  dirty=clean
  if [[ -n "$changes" ]]; then dirty=dirty; fi
}

pull_request() {
  # Same-repository branches only. Prefer a merged PR for this exact tip if a
  # branch name has served more than one PR.
  gh pr list --repo "$origin_repository" --head "$branch" --state all \
    --json number,state,headRefOid,isCrossRepository \
    --jq "[.[] | select(.isCrossRepository == false)] |
     ((map(select(.state == \"MERGED\" and .headRefOid == \"$tip\")) | first) // first) |
     select(. != null) | [.number, .state, .headRefOid] | @tsv" 2>/dev/null
}

show_worktrees() {
  local path branch tip start dirty ahead pr number state
  printf 'DIRTY\tAHEAD\tPR\tBRANCH\tWORKTREE\n'
  while IFS= read -r -d '' path; do
    if ! read_worktree "$path"; then
      printf 'unknown\t?\tunknown\t-\t%s\n' "$path"
      continue
    fi
    if git show-ref --verify --quiet "refs/remotes/origin/$branch"; then
      ahead=$(git rev-list --count "$tip" "^$start" "^refs/remotes/origin/$branch")
    else
      ahead=$(git rev-list --count "$start..$tip")
    fi
    if pr=$(pull_request); then
      IFS=$'\t' read -r number state _ <<< "$pr"
      pr=${state:-none}
      if [[ -n "$number" ]]; then pr="#$number/$pr"; fi
    else
      pr=unknown
    fi
    printf '%s\t%s\t%s\t%s\t%s\n' "$dirty" "$ahead" "$pr" "$branch" "$path"
  done < <(managed_worktrees)
}

managed_path() {
  local name=$1 path
  valid_component "$name" || fail "expected a valid worktree name"
  while IFS= read -r -d '' path; do
    if [[ "$path" == "$directory/$name" ]]; then printf '%s\n' "$path"; return; fi
  done < <(managed_worktrees)
  fail "no managed worktree named $name"
}

remove_worktree() {
  local path=$1 expected_tip=$2 branch tip start dirty
  [[ "$path" != "$coordinator" ]] || fail "cannot remove the current worktree: $path"
  read_worktree "$path" || fail "could not inspect $path"
  [[ "$tip" == "$expected_tip" ]] || fail "worktree HEAD changed: $path"
  [[ "$dirty" == clean ]] || fail "worktree has uncommitted changes: $path"
  git worktree remove "$path"
  printf 'removed %s\n' "$path"
}

remove_named() {
  local path branch tip start dirty
  path=$(managed_path "$1")
  read_worktree "$path" || fail "could not inspect $path"
  [[ "$dirty" == clean ]] || fail "worktree has uncommitted changes: $path"

  if ! git merge-base --is-ancestor "$tip" "$start"; then
    git fetch --no-tags origin "+refs/heads/$branch:refs/remotes/origin/$branch" >&2 ||
      fail "could not verify pushed commits on origin/$branch"
    git merge-base --is-ancestor "$tip" "refs/remotes/origin/$branch" ||
      fail "worktree has unpushed commits: $path"
  fi
  remove_worktree "$path" "$tip"
}

merged_tip() {
  local pr number state head
  pr=$(pull_request) || return 1
  IFS=$'\t' read -r number state head <<< "$pr"
  [[ "$state" == MERGED && "$head" == "$tip" ]] || return 1
  printf '#%s/%s' "$number" "$state"
}

merged_worktrees() {
  local path branch tip start dirty pr
  if (( $# )); then
    path=$(managed_path "$1")
    read_worktree "$path" || fail "could not inspect $path"
    [[ "$dirty" == clean ]] || fail "worktree has uncommitted changes: $path"
    pr=$(merged_tip) || fail "could not verify a merged PR for the current HEAD of $path"
    remove_worktree "$path" "$tip"
    return
  fi

  while IFS= read -r -d '' path; do
    [[ "$path" != "$coordinator" ]] || continue
    read_worktree "$path" && [[ "$dirty" == clean ]] || continue
    if pr=$(merged_tip); then printf '%s\t%s\n' "$pr" "$path"; fi
  done < <(managed_worktrees)
}

action=${1:-}
case "$action" in
  -h|--help) usage; exit 0 ;;
  new|ls|rm|gc) shift ;;
  *) usage >&2; exit 1 ;;
esac
case "$action" in
  new) (( $# >= 1 )) || fail "new needs a name" ;;
  ls) (( $# == 0 )) || fail "ls takes no arguments" ;;
  rm) (( $# == 1 )) || fail "rm needs one name" ;;
  gc)
    [[ "${1:-}" == --merged ]] || fail "gc requires --merged"
    shift
    if (( $# )); then
      [[ $# == 2 && "$1" == --confirm ]] || fail "expected --confirm NAME"
      shift
    fi
    ;;
esac
root=${MSTACK_WORKTREE_ROOT:-"$HOME/dev/worktrees"}
[[ "$root" == /* ]] || fail "MSTACK_WORKTREE_ROOT must be absolute"
coordinator=$(git rev-parse --show-toplevel)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
repo_directory

case "$action" in
  new) new_worktree "$@" ;;
  ls) show_worktrees ;;
  rm) remove_named "$1" ;;
  gc) merged_worktrees "$@" ;;
esac
