#!/usr/bin/env python3
"""Compare two upstream pstack versions with the bundled copy, file by file.

The upstream tree comes from a cached blobless clone outside the working tree.
The report says, for every file upstream changed, whether the bundle still has
the base version, already has the newer one, or has diverged.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN_FILE = Path(__file__).resolve().parent / "upstream-base.json"
FULL_SHA = re.compile(r"[0-9a-f]{40}")
SHORT_SHA = re.compile(r"[0-9a-f]{4,39}")
NO_PEER = {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}
FETCH_CHUNK = 200
PLUGIN_JSON = ".cursor-plugin/plugin.json"

# id, one-line meaning, what a triager does with it
CLASSES = [
    ("same-as-from", "원본이 바뀌었고 번들은 from 그대로", "흡수 후보. 변경 내용을 읽고 정한다"),
    ("diverged-annotation", "원본이 바뀌었고 번들은 from에 줄만 더한 상태", "원본 변경은 흡수하지 않았고 mstack이 문장을 더했다"),
    ("diverged", "원본이 바뀌었고 번들이 from과 to 어느 쪽과도 다름", "mstack 수정, 부분 흡수, 다른 원본 버전 중 하나. 번들↔to 크기로 가늠한다"),
    ("added-missing", "원본이 새로 추가했고 번들에 없음", "흡수할지 정한다"),
    ("deleted-present", "원본이 지웠고 번들에는 남음", "같이 지울지 정한다"),
    ("modified-removed", "원본이 바꿨지만 번들이 그 파일을 지웠음", "의도한 삭제인지 확인한다"),
    ("same-as-to", "번들이 이미 to 내용", "할 일 없음"),
    ("deleted-absent", "원본이 지웠고 번들에도 없음", "할 일 없음"),
    ("mstack-edit", "원본은 안 바뀌었고 번들이 from과 다름", "mstack 고유 수정"),
    ("mstack-removed", "원본은 안 바뀌었고 번들에서 지운 파일", "mstack 고유 삭제"),
    ("bundle-only", "from과 to 어디에도 없는 번들 파일", "mstack이 더한 파일"),
]
CLASS_IDS = [c[0] for c in CLASSES]
AREA_ORDER = ["skills", "playbooks", "agents", "automations", "docs", "scripts"]


@dataclass(frozen=True)
class Change:
    status: str
    path: str
    old_path: str | None
    from_oid: str | None
    to_oid: str | None
    added: int | None = None
    removed: int | None = None


@dataclass
class Row:
    cls: str
    area: str
    path: str
    status: str = ""
    old_path: str | None = None
    upstream_added: int | None = None
    upstream_removed: int | None = None
    from_added: int | None = None
    from_removed: int | None = None
    to_added: int | None = None
    to_removed: int | None = None
    note: str = ""

    def impact(self):
        if self.upstream_added is not None or self.upstream_removed is not None:
            return (self.upstream_added or 0) + (self.upstream_removed or 0)
        return (self.from_added or 0) + (self.from_removed or 0)


def load_pin(path=PIN_FILE):
    return json.loads(Path(path).read_text())


def blob_oid(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()


def area_of(path):
    parts = path.split("/")
    if "playbooks" in parts[:-1]:
        return "playbooks"
    if "scripts" in parts[:-1]:
        return "scripts"
    if len(parts) == 1:
        return "root"
    return "manifest" if parts[0] == ".cursor-plugin" else parts[0]


def make_matcher(patterns, directory):
    cleaned = []
    for p in patterns or []:
        p = p.strip("/")
        if p.startswith(directory + "/"):
            p = p[len(directory) + 1:]
        if p:
            cleaned.append(p)
    if not cleaned:
        return lambda path: True

    def match(path):
        return any(path == p or path.startswith(p + "/") or fnmatch.fnmatchcase(path, p) for p in cleaned)

    return match


def is_additions_only(base, other):
    """True when other is base with whole lines inserted and none removed or changed."""
    it = iter(other.split(b"\n"))
    return all(any(line == candidate for candidate in it) for line in base.split(b"\n"))


def git_env():
    env = {k: v for k, v in os.environ.items() if k not in NO_PEER}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    return env


def run_git(*args, repo=None, cwd=None, input=None, lazy=True, check=True):
    cmd = ["git"] + (["-C", str(repo)] if repo else []) + list(args)
    env = git_env()
    if not lazy:
        env["GIT_NO_LAZY_FETCH"] = "1"
    proc = subprocess.run(cmd, cwd=cwd, env=env, input=input, capture_output=True)
    if check and proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args[:3])} failed: {proc.stderr.decode(errors='replace').strip()}")
    return proc


def line_stat(a, b, workdir):
    """Added and removed line counts from a to b, or None for binary content."""
    if a == b:
        return (0, 0)
    (workdir / "a").write_bytes(a)
    (workdir / "b").write_bytes(b)
    out = run_git("diff", "--no-index", "--numstat", "--no-renames", "--", "a", "b",
                  cwd=workdir, check=False).stdout.decode(errors="replace")
    fields = out.split("\t")
    if len(fields) < 3 or fields[0] == "-":
        return None
    return (int(fields[0]), int(fields[1]))


class Upstream:
    """A cached blobless clone of the upstream repository, read through git only."""

    def __init__(self, url, cache, offline=False):
        self.url = url
        self.repo = Path(cache) / "upstream.git"
        self.resolver = Path(cache) / "commits.git"
        self.offline = offline

    def _init(self, repo):
        if repo.exists():
            run_git("remote", "set-url", "origin", self.url, repo=repo)
            return
        if self.offline:
            raise SystemExit(f"--offline: no cache at {repo}")
        repo.parent.mkdir(parents=True, exist_ok=True)
        run_git("init", "-q", "--bare", str(repo))
        run_git("remote", "add", "origin", self.url, repo=repo)

    def _init_main(self):
        fresh = not self.repo.exists()
        self._init(self.repo)
        if fresh:
            run_git("config", "remote.origin.promisor", "true", repo=self.repo)
            run_git("config", "remote.origin.partialclonefilter", "blob:none", repo=self.repo)

    def _local_commit(self, ref):
        for repo in (self.repo, self.resolver):
            if repo.exists():
                proc = run_git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", repo=repo, lazy=False, check=False)
                if proc.returncode == 0:
                    return proc.stdout.decode().strip()
        return None

    def _fetch_history(self):
        self._init(self.resolver)
        run_git("fetch", "-q", "--no-tags", "--filter=tree:0", "origin", "+HEAD:refs/upstream/head", repo=self.resolver)

    def _ls_remote(self, ref):
        names = [ref] if ref == "HEAD" or ref.startswith("refs/") else \
            [f"refs/tags/{ref}^{{}}", f"refs/tags/{ref}", f"refs/heads/{ref}"]
        patterns = [n.removesuffix("^{}") for n in names]
        out = run_git("ls-remote", self.url, *dict.fromkeys(patterns)).stdout.decode()
        found = {}
        for line in out.splitlines():
            sha, _, name = line.partition("\t")
            found[name] = sha
        for name in names:
            if name in found:
                return found[name]
        raise SystemExit(f"cannot resolve {ref!r} in {self.url}")

    def resolve(self, ref):
        if FULL_SHA.fullmatch(ref):
            return ref
        if SHORT_SHA.fullmatch(ref):
            sha = self._local_commit(ref)
            if not sha and not self.offline:
                self._fetch_history()
                sha = self._local_commit(ref)
            if sha:
                return sha
        if self.offline:
            raise SystemExit(f"--offline: cannot resolve {ref!r} from the cache")
        return self._ls_remote(ref)

    def ensure_commit(self, sha):
        if self.repo.exists():
            if run_git("cat-file", "-e", f"{sha}^{{tree}}", repo=self.repo, lazy=False, check=False).returncode == 0:
                return
        if self.offline:
            raise SystemExit(f"--offline: commit {sha} is not cached")
        self._init_main()
        run_git("fetch", "-q", "--no-tags", "--depth=1", "--filter=blob:none", "origin", sha, repo=self.repo)

    def tree(self, sha, directory):
        out = run_git("ls-tree", "-r", "-z", sha, "--", directory, repo=self.repo).stdout
        files = {}
        prefix = directory + "/"
        for record in out.split(b"\0"):
            if not record:
                continue
            meta, _, name = record.partition(b"\t")
            mode, kind, oid = meta.decode().split()
            path = name.decode(errors="surrogateescape")
            if kind == "blob" and path.startswith(prefix):
                files[path[len(prefix):]] = oid
        return files

    def ensure_blobs(self, oids):
        oids = sorted(set(oids))
        if not oids:
            return
        def missing():
            out = run_git("cat-file", "--batch-check", repo=self.repo, input="\n".join(oids).encode() + b"\n", lazy=False).stdout
            return [line.split()[0] for line in out.decode().splitlines() if line.endswith(" missing")]
        todo = missing()
        if todo and self.offline:
            raise SystemExit(f"--offline: {len(todo)} blobs are not cached")
        for i in range(0, len(todo), FETCH_CHUNK):
            run_git("fetch", "-q", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "origin",
                    *todo[i:i + FETCH_CHUNK], repo=self.repo)
        if todo and missing():
            raise SystemExit("some upstream blobs could not be fetched")

    def read_blobs(self, oids):
        oids = sorted(set(oids))
        self.ensure_blobs(oids)
        out = run_git("cat-file", "--batch", repo=self.repo, input="\n".join(oids).encode() + b"\n").stdout
        blobs, pos = {}, 0
        while pos < len(out):
            end = out.index(b"\n", pos)
            oid, _, size = out[pos:end].decode().split()
            blobs[oid] = out[end + 1:end + 1 + int(size)]
            pos = end + 1 + int(size) + 1
        return blobs

    def changes(self, from_sha, to_sha, from_tree, to_tree, directory):
        differing = [oid for p in set(from_tree) | set(to_tree) if from_tree.get(p) != to_tree.get(p)
                     for oid in (from_tree.get(p), to_tree.get(p)) if oid]
        self.ensure_blobs(differing)
        args = ["diff-tree", "-r", "-M", "-z", "--no-ext-diff"]
        raw = run_git(*args, "--raw", from_sha, to_sha, "--", directory, repo=self.repo).stdout.split(b"\0")
        num = run_git(*args, "--numstat", from_sha, to_sha, "--", directory, repo=self.repo).stdout.split(b"\0")
        stats, i = {}, 0
        while i < len(num) and num[i]:
            added, removed, name = num[i].split(b"\t", 2)
            if name:
                key, i = name, i + 1
            else:
                key, i = num[i + 2], i + 3
            stats[key.decode(errors="surrogateescape")] = (None, None) if added == b"-" else (int(added), int(removed))
        result, i = [], 0
        while i < len(raw) and raw[i]:
            _, _, from_oid, to_oid, status = raw[i][1:].decode().split(" ")
            if status[0] in "RC":
                old, new, i = raw[i + 1], raw[i + 2], i + 3
            else:
                old, new, i = None, raw[i + 1], i + 2
            new = new.decode(errors="surrogateescape")
            old = old.decode(errors="surrogateescape") if old else None
            if status[0] == "C":
                status, old = "A", None
            if not new.startswith(directory + "/"):
                continue
            new = new[len(directory) + 1:]
            old = old[len(directory) + 1:] if old else None
            added, removed = stats.get(f"{directory}/{new}", (None, None))
            zero = "0" * len(from_oid)
            result.append(Change("M" if status[0] == "T" else status[0], new, old,
                                 None if from_oid == zero else from_oid, None if to_oid == zero else to_oid,
                                 added, removed))
        return sorted(result, key=lambda c: c.path)

    def plugin_version(self, tree):
        oid = tree.get(PLUGIN_JSON)
        if not oid:
            return None
        try:
            return json.loads(self.read_blobs([oid])[oid]).get("version")
        except (ValueError, AttributeError):
            return None


def bundle_files(repo_root, bundle_dir):
    """Map each bundled path, relative to the bundle directory, to its bytes."""
    base = Path(repo_root) / bundle_dir
    proc = run_git("ls-files", "-z", "--", bundle_dir, cwd=repo_root, check=False)
    names = [n.decode(errors="surrogateescape") for n in proc.stdout.split(b"\0") if n] if proc.returncode == 0 else []
    if not names:
        names = [str(p.relative_to(repo_root)) for p in sorted(base.rglob("*")) if p.is_file() and p.name != ".DS_Store"]
    files = {}
    for name in names:
        try:
            files[name[len(bundle_dir) + 1:]] = (Path(repo_root) / name).read_bytes()
        except (FileNotFoundError, IsADirectoryError):
            continue
    return files


def analyze(from_tree, to_tree, changes, bundle, read_blob, match, workdir):
    """Classify every upstream change and every bundle-only difference."""
    boids = {p: blob_oid(d) for p, d in bundle.items()}
    rows = []

    def stat(a, b):
        s = line_stat(a, b, workdir)
        return s if s else (None, None)

    for ch in changes:
        if not (match(ch.path) or (ch.old_path and match(ch.old_path))):
            continue
        row = Row("", area_of(ch.path), ch.path, ch.status, ch.old_path, ch.added, ch.removed)
        notes = [f"이전 경로 {ch.old_path}"] if ch.old_path else []
        if ch.added is None:
            notes.append("바이너리")
        bpath = ch.path
        if ch.status == "R" and ch.path not in boids and ch.old_path in boids:
            bpath = ch.old_path
            notes.append("번들은 이전 경로에 있음")
        boid = boids.get(bpath)
        if ch.status == "D":
            if boid is None:
                row.cls = "deleted-absent"
            else:
                row.cls = "deleted-present"
                same = boid == ch.from_oid
                notes.append("번들은 from 그대로" if same else "번들이 from과 다름")
                if not same:
                    row.from_added, row.from_removed = stat(read_blob(ch.from_oid), bundle[bpath])
        elif boid is None:
            row.cls = "added-missing" if ch.status == "A" else "modified-removed"
        elif bpath == ch.path and boid == ch.to_oid:
            row.cls = "same-as-to"
        elif boid == ch.from_oid:
            row.cls = "same-as-from"
        elif boid == ch.to_oid:
            row.cls = "same-as-to"
        else:
            row.cls = "diverged"
            data = bundle[bpath]
            if ch.from_oid:
                base = read_blob(ch.from_oid)
                row.from_added, row.from_removed = stat(base, data)
                if is_additions_only(base, data):
                    row.cls = "diverged-annotation"
            else:
                notes.append("원본이 새로 추가한 경로에 번들이 다른 파일을 가짐")
            if ch.to_oid:
                row.to_added, row.to_removed = stat(read_blob(ch.to_oid), data)
        row.note = "; ".join(notes)
        rows.append(row)

    identical = 0
    for path in sorted(set(from_tree) & set(to_tree)):
        if from_tree[path] != to_tree[path] or not match(path):
            continue
        boid = boids.get(path)
        if boid == from_tree[path]:
            identical += 1
        elif boid is None:
            rows.append(Row("mstack-removed", area_of(path), path))
        else:
            row = Row("mstack-edit", area_of(path), path)
            base = read_blob(from_tree[path])
            row.from_added, row.from_removed = stat(base, bundle[path])
            if is_additions_only(base, bundle[path]):
                row.note = "from에 줄만 더함"
            rows.append(row)
    for path in sorted(boids):
        if path not in from_tree and path not in to_tree and match(path):
            rows.append(Row("bundle-only", area_of(path), path))
    return rows, identical


def sort_rows(rows):
    def key(r):
        area = AREA_ORDER.index(r.area) if r.area in AREA_ORDER else len(AREA_ORDER)
        return (CLASS_IDS.index(r.cls), area, r.area, -r.impact(), r.path)
    return sorted(rows, key=key)


def signed(added, removed):
    return "" if added is None and removed is None else f"+{added or 0} −{removed or 0}"


def render_markdown(meta, counts, rows):
    lines = ["# pstack 원본 비교", ""]
    lines.append(f"- 원본 저장소: {meta['repository']} (`{meta['directory']}/`)")
    for side in ("from", "to"):
        info = meta[side]
        lines.append(f"- {side}: `{info['ref']}` → `{info['commit']}` (pstack {info['version'] or '버전 없음'})")
    lines.append(f"- 번들: `{meta['bundle']['path']}` (plugin.json 버전 {meta['bundle']['version'] or '없음'})")
    lines.append(f"- 경로 필터: {', '.join(meta['filter']) if meta['filter'] else '없음'}")
    lines += ["", "표의 `+a −r`은 줄 수다. 원본 변경은 from→to, 번들↔from과 번들↔to는 번들 파일이 각 버전과 다른 정도다.", ""]

    lines += ["## 요약", "", f"- from 파일 {counts['from_files']}개, to 파일 {counts['to_files']}개, 번들 파일 {counts['bundle_files']}개",
              f"- 원본이 바꾼 파일 {counts['upstream_changed']}개(수정·추가·삭제·이름 변경)",
              f"- 원본이 안 바꿨고 번들도 from 그대로인 파일 {counts['untouched_identical']}개 (아래 표에서 제외)", ""]
    areas = sorted({r.area for r in rows}, key=lambda a: (AREA_ORDER.index(a) if a in AREA_ORDER else len(AREA_ORDER), a))
    lines.append("| 분류 | 합계 | " + " | ".join(areas) + " | 원본 변경 줄 |")
    lines.append("|---|---:|" + "---:|" * len(areas) + "---:|")
    for cls, meaning, _ in CLASSES:
        group = [r for r in rows if r.cls == cls]
        cells = [str(sum(1 for r in group if r.area == a) or "") for a in areas]
        total = signed(sum(r.upstream_added or 0 for r in group), sum(r.upstream_removed or 0 for r in group)) \
            if any(r.upstream_added is not None or r.upstream_removed is not None for r in group) else ""
        lines.append(f"| `{cls}` | {len(group)} | " + " | ".join(cells) + f" | {total} |")
    lines += ["", "## 분류 설명", ""]
    for cls, meaning, action in CLASSES:
        lines.append(f"- `{cls}`: {meaning}. {action}.")
    for cls, meaning, _ in CLASSES:
        group = [r for r in rows if r.cls == cls]
        if not group:
            continue
        lines += ["", f"## `{cls}` ({len(group)})", "", meaning, ""]
        for area in areas:
            part = [r for r in group if r.area == area]
            if not part:
                continue
            lines += [f"### {area} ({len(part)})", "", "| 파일 | 상태 | 원본 변경 | 번들↔from | 번들↔to | 메모 |", "|---|---|---|---|---|---|"]
            for r in part:
                lines.append(f"| `{r.path}` | {r.status} | {signed(r.upstream_added, r.upstream_removed)} | "
                             f"{signed(r.from_added, r.from_removed)} | {signed(r.to_added, r.to_removed)} | {r.note} |")
            lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


TSV_COLUMNS = ["class", "area", "path", "status", "old_path", "upstream_added", "upstream_removed",
               "bundle_vs_from_added", "bundle_vs_from_removed", "bundle_vs_to_added", "bundle_vs_to_removed", "note"]


def render_tsv(rows):
    def cell(v):
        return "" if v is None else str(v).replace("\t", " ").replace("\n", " ")
    out = ["\t".join(TSV_COLUMNS)]
    for r in rows:
        out.append("\t".join(cell(v) for v in (r.cls, r.area, r.path, r.status, r.old_path, r.upstream_added,
                                               r.upstream_removed, r.from_added, r.from_removed, r.to_added,
                                               r.to_removed, r.note)))
    return "\n".join(out) + "\n"


def render_json(meta, counts, rows):
    files = [dict(zip(TSV_COLUMNS, (r.cls, r.area, r.path, r.status or None, r.old_path, r.upstream_added,
                                    r.upstream_removed, r.from_added, r.from_removed, r.to_added, r.to_removed,
                                    r.note or None))) for r in rows]
    by_class = {c: sum(1 for r in rows if r.cls == c) for c in CLASS_IDS}
    return json.dumps({"meta": meta, "counts": {**counts, "by_class": by_class}, "files": files},
                      ensure_ascii=False, indent=2) + "\n"


def default_cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "mstack" / "upstream-diff"


def parse_args(argv, pin):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--from", dest="from_ref", default=pin["commit"], help="원본의 기준 ref (기본: 번들 기준 커밋)")
    p.add_argument("--to", dest="to_ref", default="HEAD", help="원본의 비교 대상 ref (기본: 기본 브랜치 끝)")
    p.add_argument("--path", action="append", default=[], metavar="PREFIX",
                   help="pstack/ 기준 경로 접두사나 글롭. 여러 번 줄 수 있다")
    p.add_argument("--out", help="결과를 쓸 디렉터리 (기본: 캐시 아래 reports/<from>..<to>)")
    p.add_argument("--cache-dir", help="원본 캐시 위치 (기본: ${XDG_CACHE_HOME:-~/.cache}/mstack/upstream-diff)")
    p.add_argument("--offline", action="store_true", help="네트워크 없이 캐시만 쓴다")
    p.add_argument("--repository", default=pin["repository"], help=argparse.SUPPRESS)
    p.add_argument("--bundle-root", default=str(ROOT), help=argparse.SUPPRESS)
    return p.parse_args(argv)


def main(argv=None):
    pin = load_pin()
    args = parse_args(argv, pin)
    directory = pin["directory"]
    cache = Path(args.cache_dir) if args.cache_dir else default_cache_dir()
    up = Upstream(args.repository, cache, args.offline)
    from_sha, to_sha = up.resolve(args.from_ref), up.resolve(args.to_ref)
    up.ensure_commit(from_sha)
    up.ensure_commit(to_sha)
    from_tree, to_tree = up.tree(from_sha, directory), up.tree(to_sha, directory)
    changes = up.changes(from_sha, to_sha, from_tree, to_tree, directory)
    bundle = bundle_files(args.bundle_root, pin["bundle"])
    match = make_matcher(args.path, directory)
    bundle_version = None
    if PLUGIN_JSON in bundle:
        try:
            bundle_version = json.loads(bundle[PLUGIN_JSON]).get("version")
        except ValueError:
            pass
    with tempfile.TemporaryDirectory() as tmp:
        blobs = {}

        def read_blob(oid):
            if oid not in blobs:
                blobs.update(up.read_blobs([oid]))
            return blobs[oid]

        needed = {oid for ch in changes for oid in (ch.from_oid, ch.to_oid) if oid}
        needed |= {from_tree[p] for p in set(from_tree) & set(to_tree) if from_tree[p] == to_tree[p]
                   and bundle.get(p) is not None and blob_oid(bundle[p]) != from_tree[p]}
        blobs.update(up.read_blobs(needed))
        rows, identical = analyze(from_tree, to_tree, changes, bundle, read_blob, match, Path(tmp))
    rows = sort_rows(rows)
    meta = {
        "repository": args.repository.removesuffix(".git"),
        "directory": directory,
        "from": {"ref": args.from_ref, "commit": from_sha, "version": up.plugin_version(from_tree)},
        "to": {"ref": args.to_ref, "commit": to_sha, "version": up.plugin_version(to_tree)},
        "bundle": {"path": pin["bundle"], "version": bundle_version},
        "filter": args.path,
    }
    counts = {"from_files": len(from_tree), "to_files": len(to_tree), "bundle_files": len(bundle),
              "upstream_changed": len(changes), "untouched_identical": identical}
    out = Path(args.out) if args.out else cache / "reports" / f"{from_sha[:8]}..{to_sha[:8]}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "upstream-diff.md").write_text(render_markdown(meta, counts, rows))
    (out / "upstream-diff.tsv").write_text(render_tsv(rows))
    (out / "upstream-diff.json").write_text(render_json(meta, counts, rows))

    print(f"from {from_sha} pstack {meta['from']['version']}")
    print(f"to   {to_sha} pstack {meta['to']['version']}")
    print(f"원본이 바꾼 파일 {len(changes)}개")
    for cls in CLASS_IDS:
        n = sum(1 for r in rows if r.cls == cls)
        if n:
            print(f"  {cls:20} {n}")
    print(f"결과: {out}/upstream-diff.{{md,tsv,json}}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
