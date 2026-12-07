#!/usr/bin/env python3
# Copyright 2026 the Denext authors. MIT license.
"""Moves the denext line's `v8` submodule to a newer tag on its V8 branch.

The denext line (DENEXT.md) pins `v8` at a release tag on Chromium's
`branch-heads/<major>.<minor>` and takes Google's security merges there as
patch-level bumps. This is upstream's tools/auto_update_v8.ts, pointed at the
branch the pin is on instead of a denoland tracking branch, and run by hand
(.github/workflows/v8-patch-bump.yml, workflow_dispatch only; majors are
moved by hand):

1. reads the pinned V8 version and resolves the target: `--tag <x.y.z.w>`, or
   by default the newest tag of `branch-heads/<major>.<minor>` (the version
   its head commit carries). A tag of another major.minor, or one older than
   the pin, is refused. Stops (exit 0) when the pin already is the target;
2. compares V8's DEPS at the pin and the target: every submodule of this
   repository whose DEPS pin moved (`build`, `third_party/icu`, ...) moves
   with it (the `tools/win` pin also moves release-denext.yml's
   TOOLS_WIN_REV: a workflow file, which the Actions token may not push, so
   that bump is refused under Actions and done locally);
3. checks that the denext/patches/v8 and denext/patches/build series still
   apply to the new `v8` and `build`: each patch in order (`git apply
   --cached` onto a throwaway index of the new tree, so a later patch is
   checked on top of the earlier ones);
4. bumps the crate's `+denext.<n>` build metadata (Cargo.toml, Cargo.lock)
   and the README's V8 version (not the release workflow's default tag: the
   release is dispatched with the tag, and a workflow file can't be pushed
   with the Actions token), and writes
   the release notes and a DENEXT.md section listing the merges between the
   two tags (subjects, with the crbug ids of each commit's Bug:/Fixed: lines);
5. commits on `denext/v8-<version>`, pushes, and opens (or updates) a pull
   request against the base branch. The release follows the merge: dispatch
   release-denext.yml with the new tag.

It also reports how long a newer tag than the pin has been on the branch (the
deno fork's engine staleness gate fails a runtime tag once that passes
PATCH_LAG_DAYS days).

Every fetch goes into a scratch repository (blob-less, `--work-dir`, a
temporary directory by default), never into the `v8` / `build` checkouts.

Usage: denext_patch_bump.py [--tag <x.y.z.w>] [--base <branch>] [--dry-run]
                            [--now <ISO time>] [--work-dir <dir>]
  --dry-run  print what would change, the release notes and the pull
             request; write, commit and push nothing (local use)
Env:   GH_TOKEN (the push and `gh pr`; not needed with --dry-run)
Exits 0 (bumped, or nothing to do), or 1 with the reason.
"""

import argparse
import base64
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V8_REMOTE = "https://chromium.googlesource.com/v8/v8"
# A file at a revision, base64-encoded (gitiles).
V8_FILE_URL = V8_REMOTE + "/+/{rev}/{path}?format=TEXT"
# How much of the branch to fetch first: each merge is two commits (the fix
# and its `Version` commit), so this is months of a release branch.
BRANCH_DEPTH = 500
BRANCH_DEPTH_MAX = 4000
# The deno fork's engine staleness gate allows a newer tag this many days.
PATCH_LAG_DAYS = 14
TIMEOUT_SECONDS = 30
RELEASE_WORKFLOW = ".github/workflows/release-denext.yml"
PATCHES = "denext/patches"
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)\.(\d+)$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")

# ---------------------------------------------------------------------------
# Pure helpers (tools/denext_patch_bump_test.py)


def v8_version(header):
  """"15.8.62.91" from a v8-version.h, or None."""
  parts = []
  for macro in ("MAJOR_VERSION", "MINOR_VERSION", "BUILD_NUMBER",
                "PATCH_LEVEL"):
    m = re.search(rf"^#define V8_{macro} (\d+)\s*$", header, re.M)
    if not m:
      return None
    parts.append(m.group(1))
  return ".".join(parts)


def version_key(version):
  """(15, 8, 62, 91) for "15.8.62.91"; ValueError for anything else."""
  m = VERSION_RE.match(version or "")
  if not m:
    raise ValueError(f"not a V8 version: {version!r}")
  return tuple(int(g) for g in m.groups())


def branch_of(version):
  """The `branch-heads/` name of a V8 version: 15.8.62.91 -> 15.8."""
  version_key(version)
  return ".".join(version.split(".")[:2])


def milestone_of(version):
  """Chrome's milestone for a V8 version: 15.8.x -> 158, 16.0.x -> 160."""
  major, minor = version_key(version)[:2]
  return major * 10 + minor


def check_target(old_version, new_version):
  """None when `new_version` is a patch bump of `old_version`, else why not.
  Equal versions are fine here (the caller stops: nothing to do)."""
  if branch_of(new_version) != branch_of(old_version):
    return (f"{new_version} is not on branch-heads/{branch_of(old_version)}: "
            "a major/minor move is done by hand (DENEXT.md)")
  if version_key(new_version) < version_key(old_version):
    return f"{new_version} is older than the pinned {old_version}"
  return None


def bump_crate_version(version):
  """158.0.0+denext.1 -> 158.0.0+denext.2."""
  m = re.match(r"^(\d+\.\d+\.\d+)\+denext\.(\d+)$", version)
  if not m:
    raise ValueError(f"not a denext crate version: {version!r}")
  return f"{m.group(1)}+denext.{int(m.group(2)) + 1}"


def release_tag(crate_version):
  """158.0.0+denext.2 -> v158.0.0-denext.2 (release-denext.yml's form)."""
  return "v" + crate_version.replace("+", "-", 1)


def crate_version(cargo_toml):
  m = re.search(r'^version = "([^"]+)"$', cargo_toml, re.M)
  if not m:
    raise ValueError("no version in Cargo.toml")
  return m.group(1)


def replace_once(text, pattern, replacement, what):
  new, n = re.subn(pattern, replacement, text, count=1, flags=re.M)
  if n != 1:
    raise ValueError(f"could not find {what}")
  return new


def bump_cargo_toml(text, old, new):
  return replace_once(text, rf'^version = "{re.escape(old)}"$',
                      f'version = "{new}"', "the crate version in Cargo.toml")


def bump_cargo_lock(text, old, new):
  return replace_once(
    text, rf'^(name = "v8"\nversion = )"{re.escape(old)}"$', rf'\1"{new}"',
    "the v8 package in Cargo.lock")


def bump_readme(text, version):
  return replace_once(text, r"^V8 Version: \S+", f"V8 Version: {version}",
                      "the V8 version line in README.md")


def bump_release_workflow(text, old_tag, new_tag, tools_win=None):
  text = replace_once(text, rf"^(\s+default: ){re.escape(old_tag)}$",
                      rf"\g<1>{new_tag}",
                      f"default: {old_tag} in {RELEASE_WORKFLOW}")
  if tools_win:
    text = replace_once(text, r"^(\s+TOOLS_WIN_REV: )[0-9a-f]{40}$",
                        rf"\g<1>{tools_win}",
                        f"TOOLS_WIN_REV in {RELEASE_WORKFLOW}")
  return text


def submodule_paths(gitmodules):
  """The `path = ...` entries of a .gitmodules file, in order."""
  return re.findall(r"^\s*path\s*=\s*(\S+)\s*$", gitmodules, re.M)


def deps_pins(deps_text):
  """{path: revision} of the git dependencies in a V8 DEPS file.

  DEPS is Python; it is evaluated as upstream's tools/v8_deps.py does, with
  no builtins. Entries without a git URL (`dep_type: gcs` / cipd) are left
  out."""
  ns = {"__builtins__": {}, "Str": str}

  def var(name):
    if name == "rbe_instance":
      return "projects/rbe-chromium-untrusted/instances/default_instance"
    return ns["vars"][name]

  ns["Var"] = var
  exec(compile(deps_text, "DEPS", "exec"), ns)  # pylint: disable=exec-used
  pins = {}
  for path, dep in (ns.get("deps") or {}).items():
    url = dep if isinstance(dep, str) else (dep or {}).get("url")
    if isinstance(url, str) and "@" in url:
      pins[path] = url.rsplit("@", 1)[1]
  return pins


def moved_submodules(old_pins, new_pins, paths, current):
  """[(path, old gitlink, new revision)] for each submodule of `paths` (not
  `v8`) whose DEPS pin differs between the two DEPS files and from the
  gitlink this repository records (`current`, {path: sha})."""
  moved = []
  for path in paths:
    if path == "v8" or path not in new_pins:
      continue
    new = new_pins[path]
    if new == old_pins.get(path) or new == current.get(path):
      continue
    if not SHA_RE.match(new):
      raise ValueError(f"DEPS pins {path} at {new!r}, not a commit")
    moved.append((path, current.get(path), new))
  return moved


def parse_log(raw):
  """`git log --format=%H%x00%ct%x00%B%x1e` output, newest first, as the
  merges oldest first: (short sha, subject, bug ids, aware UTC datetime). A
  `Version x.y.z.w` commit is left out (it only stamps the release)."""
  out = []
  for record in raw.split("\x1e"):
    record = record.strip("\n")
    if not record:
      continue
    sha, ctime, message = record.split("\x00", 2)
    subject = message.split("\n", 1)[0].strip()
    if re.match(r"^Version \d+\.\d+\.\d+\.\d+$", subject):
      continue
    bugs = []
    for line in message.splitlines():
      m = re.match(r"^(?:Bug|Fixed)\s*[:=]\s*(.+)$", line.strip())
      if not m:
        continue
      for b in m.group(1).split(","):
        b = b.strip().split(":")[-1].strip()
        if b and b.lower() != "none" and b not in bugs:
          bugs.append(b)
    when = datetime.datetime.fromtimestamp(int(ctime), datetime.timezone.utc)
    out.append((sha[:11], subject, bugs, when))
  out.reverse()
  return out


def first_newer_tag(raw):
  """(version, aware UTC datetime) of the oldest `Version x.y.z.w` commit in
  `git log --format=%H%x00%ct%x00%B%x1e` output (newest first): the first
  tag past the pin. None when the range has none."""
  found = None
  for record in raw.split("\x1e"):
    record = record.strip("\n")
    if not record:
      continue
    _, ctime, message = record.split("\x00", 2)
    m = re.match(r"^Version (\d+\.\d+\.\d+\.\d+)$",
                 message.split("\n", 1)[0].strip())
    if m:
      found = (m.group(1), datetime.datetime.fromtimestamp(
        int(ctime), datetime.timezone.utc))
  return found


def lag_days(since, now):
  """Whole days from `since` (the first newer tag) to `now`: the deno fork's
  engine staleness gate fails a runtime tag past PATCH_LAG_DAYS."""
  return int((now - since).total_seconds() // 86400)


def merge_lines(merge_list):
  lines = []
  for sha, subject, bugs, _ in merge_list:
    bug_text = f" (crbug {', '.join(bugs)})" if bugs else ""
    lines.append(f"- `{sha}` {subject}{bug_text}.")
  return lines


def count_milestone(merge_list, milestone):
  tag = f"[M{milestone}"
  return sum(1 for m in merge_list if m[1].startswith(tag))


def deps_sentence(moved):
  if not moved:
    return "V8's `DEPS` moved no submodule"
  return ("V8's `DEPS` moved " + ", ".join(
    f"`{p}` ({(o or '?')[:10]} -> {n[:10]})" for p, o, n in moved))


def release_notes(old_version, new_version, new_crate, branch, tag_date,
                  merge_list, header_changes, moved):
  milestone = milestone_of(new_version)
  n = len(merge_list)
  api = ("V8's public headers are unchanged apart from `v8-version.h`"
         if not header_changes else "V8's public headers change: " +
         ", ".join(f"`{h}`" for h in header_changes))
  return "\n".join([
    f"V8 moves from {old_version} to **{new_version}**, a tag of "
    f"`branch-heads/{branch}` from {tag_date}; the crate is `{new_crate}`. "
    f"It adds {n} merge{'s' if n != 1 else ''} "
    f"({count_milestone(merge_list, milestone)} of them [M{milestone}]); "
    f"DENEXT.md lists each with its crbug ids. {api}; "
    f"{deps_sentence(moved)}.",
    "",
  ])


def denext_md_section(tag, old_version, new_version, old_sha, new_sha, branch,
                      tag_date, new_crate, merge_list, header_changes, moved):
  milestone = milestone_of(new_version)
  api = ("V8's public headers did not change apart from "
         "`include/v8-version.h`." if not header_changes else
         "V8's public headers changed: " +
         ", ".join(f"`{h}`" for h in header_changes) +
         "; the bindings were checked against them.")
  return "\n".join([
    f"## `{tag}`: V8 {new_version}",
    "",
    f"A patch-level move on `branch-heads/{branch}`, to its tag of "
    f"{tag_date}: the `v8` submodule moves from {old_version} "
    f"(`{old_sha[:10]}`) to {new_version} (`{new_sha[:10]}`), by "
    f"tools/denext_patch_bump.py. The merges between them "
    f"({len(merge_list)}, {count_milestone(merge_list, milestone)} "
    f"[M{milestone}]):",
    "",
    *merge_lines(merge_list),
    "",
    api,
    "",
    f"{deps_sentence(moved)}, and the `denext/patches/v8` and "
    f"`denext/patches/build` series apply unchanged. The crate is "
    f"`{new_crate}`.",
    "",
    "",
  ])


def insert_denext_section(text, section):
  """`section` before DENEXT.md's newest release section."""
  i = text.find("\n## `v")
  if i < 0:
    raise ValueError("no release section in DENEXT.md")
  return text[:i + 1] + section + text[i + 1:]


def pr_body(tag, old_version, new_version, lag, merge_list, header_changes,
            moved, notes_path):
  lines = [
    f"Moves `v8` from {old_version} to {new_version} (a tag of "
    f"`branch-heads/{branch_of(new_version)}`) and the crate to `{tag}`.",
    "",
  ]
  if lag is not None:
    state = "past" if lag > PATCH_LAG_DAYS else "within"
    lines += [
      f"A newer tag than the pin has been on the branch for {lag} days, "
      f"{state} the deno fork's {PATCH_LAG_DAYS}-day patch-lag gate.",
      "",
    ]
  if header_changes:
    lines += [
      "**Public headers changed:** " +
      ", ".join(f"`{h}`" for h in header_changes) +
      ". Check the bindings (`src/binding.cc`) before merging.",
      "",
    ]
  if moved:
    lines += [
      f"**{deps_sentence(moved)}.** The `denext/patches/build` series was "
      "checked against the new `build`; run a from-source build before "
      "merging.",
      "",
    ]
  lines += [
    "Merges:",
    "",
    *merge_lines(merge_list),
    "",
    f"Release notes: `{notes_path}`. After the merge, dispatch "
    f"release-denext.yml with tag `{tag}` (a pull request opened with the "
    "workflow token starts no workflow run, so dispatch ci.yml on this "
    "branch by hand first).",
  ]
  return "\n".join(lines)


# ---------------------------------------------------------------------------
# I/O


def run(argv, cwd=ROOT, check=True, env=None, quiet=False):
  if not quiet:
    print("$", " ".join(argv), flush=True)
  res = subprocess.run(argv, cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True,
                       env={**os.environ, **(env or {})})
  if check and res.returncode != 0:
    sys.stderr.write(res.stderr)
    raise SystemExit(f"failed: {' '.join(argv)}")
  return res


def fetch_text(url):
  req = urllib.request.Request(url, headers={"User-Agent": "denext-ci"})
  with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as res:
    return res.read().decode("utf-8")


def gitiles_file(rev, path):
  return base64.b64decode(fetch_text(V8_FILE_URL.format(rev=rev,
                                                        path=path))).decode()


def read(path):
  with open(os.path.join(ROOT, path), encoding="utf-8") as f:
    return f.read()


def write(path, text):
  full = os.path.join(ROOT, path)
  os.makedirs(os.path.dirname(full), exist_ok=True)
  with open(full, "w", encoding="utf-8") as f:
    f.write(text)


def gitlinks():
  """{path: sha} of the submodule gitlinks HEAD records."""
  out = {}
  for line in run(["git", "ls-tree", "-r", "HEAD"], quiet=True).stdout.splitlines():
    meta, path = line.split("\t", 1)
    mode, kind, sha = meta.split()
    if kind == "commit":
      out[path] = sha
  return out


def scratch_repo(work, name, remote):
  """A blob-less scratch repository under `work` fetching from `remote`."""
  path = os.path.join(work, name)
  if not os.path.isdir(path):
    # Never checked out: files are read from objects, patches checked
    # against a throwaway index.
    run(["git", "init", "--quiet", path])
    run(["git", "remote", "add", "origin", remote], cwd=path)
    # A partial clone, as `git clone --filter=blob:none` sets it up: trees
    # and commits only; a blob is fetched on its first read.
    for key, value in (("core.repositoryformatversion", "1"),
                       ("extensions.partialClone", "origin"),
                       ("remote.origin.promisor", "true"),
                       ("remote.origin.partialclonefilter", "blob:none")):
      run(["git", "config", key, value], cwd=path, quiet=True)
  return path


def branch_commits(repo, ref):
  """The commits of the fetched (shallow) history of `ref`. Not `git
  cat-file -e`: in a partial clone that fetches a missing commit lazily."""
  return set(run(["git", "rev-list", ref], cwd=repo,
                 quiet=True).stdout.split())


def ls_remote(remote, ref):
  """{ref: sha} of `ref` (and its peeled `^{}`) on `remote`."""
  out = {}
  for line in run(["git", "ls-remote", remote, ref, ref + "^{}"]).stdout.splitlines():
    sha, name = line.split("\t", 1)
    out[name] = sha
  return out


def tag_commit(remote, version):
  refs = ls_remote(remote, f"refs/tags/{version}")
  return refs.get(f"refs/tags/{version}^{{}}") or refs.get(
    f"refs/tags/{version}")


def patches_apply(repo, sha, series, work):
  """None when the series applies in order to `sha`, else git's error. The
  check runs against a throwaway index (`git apply --cached`): no checkout."""
  if not series:
    return None
  index = os.path.join(work, os.path.basename(repo) + ".index")
  if os.path.exists(index):
    os.remove(index)
  env = {"GIT_INDEX_FILE": index}
  run(["git", "read-tree", sha], cwd=repo, env=env, quiet=True)
  try:
    # One patch at a time, each applied to the index before the next is
    # checked: later patches touch lines of earlier ones, and a single
    # `git apply --check a b` checks each against the unpatched tree.
    for patch in series:
      res = run(["git", "apply", "--cached", "--whitespace=nowarn", patch],
                cwd=repo, env=env, check=False, quiet=True)
      if res.returncode != 0:
        return f"{os.path.basename(patch)}: {res.stderr or res.stdout}"
      print(f"  applies: {os.path.basename(patch)}", flush=True)
    return None
  finally:
    os.remove(index)


def series(sub):
  return sorted(glob.glob(os.path.join(ROOT, PATCHES, sub, "*.patch")))


def current_branch():
  return run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
             quiet=True).stdout.strip()


def main(argv):
  p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
  p.add_argument("--tag", help="the V8 tag to move to (default: the newest "
                 "tag of the pinned branch-heads)")
  p.add_argument("--base", help="the line branch the pull request targets "
                 "(default: the checked-out branch)")
  p.add_argument("--dry-run", action="store_true")
  p.add_argument("--now", help="ISO time to measure the lag from")
  p.add_argument("--work-dir", help="scratch repositories (kept; default: a "
                 "temporary directory, removed)")
  args = p.parse_args(argv)
  now = (datetime.datetime.fromisoformat(args.now.replace("Z", "+00:00"))
         if args.now else datetime.datetime.now(datetime.timezone.utc))
  base = args.base or current_branch()
  if args.tag:
    version_key(args.tag)

  work = args.work_dir or tempfile.mkdtemp(prefix="denext-patch-bump-")
  try:
    return bump(args, base, now, work)
  finally:
    if not args.work_dir:
      shutil.rmtree(work, ignore_errors=True)


def bump(args, base, now, work):
  links = gitlinks()
  old_sha = links["v8"]
  # Read through gitiles: the branch's name follows from the pin's version.
  old_version = v8_version(gitiles_file(old_sha, "include/v8-version.h"))
  if old_version is None:
    raise SystemExit("the pinned v8-version.h has no version")
  branch = branch_of(old_version)
  ref = f"refs/branch-heads/{branch}"
  head = ls_remote(V8_REMOTE, ref).get(ref)
  if not head:
    raise SystemExit(f"{V8_REMOTE} has no {ref}")

  v8 = scratch_repo(work, "v8", V8_REMOTE)
  depth = BRANCH_DEPTH
  tracking = f"refs/remotes/origin/{branch}"
  while True:
    run(["git", "fetch", "--quiet", "--filter=blob:none", f"--depth={depth}",
         "origin", f"+{ref}:{tracking}"], cwd=v8)
    history = branch_commits(v8, tracking)
    if old_sha in history or depth >= BRANCH_DEPTH_MAX:
      break
    depth *= 2
  if old_sha not in history:
    raise SystemExit(f"the pin {old_sha[:10]} is not in the last {depth} "
                     f"commits of {ref}")

  if args.tag:
    new_version = args.tag
  else:
    # The newest tag: the version the head carries (merges that landed after
    # the last `Version` commit wait for the next tag).
    new_version = v8_version(
      run(["git", "show", f"{head}:include/v8-version.h"], cwd=v8,
          quiet=True).stdout)
    if new_version is None:
      raise SystemExit(f"the head of {ref} has no version")
  why = check_target(old_version, new_version)
  if why:
    raise SystemExit(why)
  new_sha = tag_commit(V8_REMOTE, new_version)
  if not new_sha:
    raise SystemExit(f"{V8_REMOTE} has no tag {new_version}")
  if new_sha == old_sha or new_version == old_version:
    print(f"V8 {old_version} is already the target ({new_version} on "
          f"branch-heads/{branch}); nothing to do")
    return 0
  if new_sha not in history or run(
      ["git", "merge-base", "--is-ancestor", old_sha, new_sha], cwd=v8,
      check=False, quiet=True).returncode != 0:
    raise SystemExit(f"tag {new_version} ({new_sha[:10]}) does not descend "
                     f"from the pin on {ref}")
  print(f"branch-heads/{branch}: {old_version} ({old_sha[:10]}) -> "
        f"{new_version} ({new_sha[:10]})")

  # DEPS: the other submodules follow V8's pins.
  def deps_at(sha):
    return deps_pins(run(["git", "show", f"{sha}:DEPS"], cwd=v8,
                         quiet=True).stdout)

  moved = moved_submodules(deps_at(old_sha), deps_at(new_sha),
                           submodule_paths(read(".gitmodules")), links)
  for path, old, new in moved:
    print(f"DEPS moves {path}: {(old or '?')[:10]} -> {new[:10]}")
  header_changes = [
    h for h in run(["git", "diff", "--name-only", old_sha, new_sha, "--",
                    "include/"], cwd=v8, quiet=True).stdout.split()
    if h != "include/v8-version.h"
  ]

  # The denext patch series must still apply to the new v8 and build.
  failures = []
  err = patches_apply(v8, new_sha, series("v8"), work)
  if err:
    failures.append(f"denext/patches/v8 does not apply to {new_version}:\n{err}")
  build_sha = dict((p, n) for p, _, n in moved).get("build") or links.get(
    "build")
  if series("build") and build_sha:
    build = scratch_repo(work, "build", re.sub(
      r"\.git$", "", run(["git", "config", "-f", ".gitmodules",
                          "submodule.build.url"], quiet=True).stdout.strip()))
    # One pack with the commit and its trees (a lazy read-tree would fetch
    # tree by tree).
    run(["git", "fetch", "--quiet", "--filter=blob:none", "--depth=1",
         "origin", build_sha], cwd=build)
    err = patches_apply(build, build_sha, series("build"), work)
    if err:
      failures.append(
        f"denext/patches/build does not apply to build {build_sha[:10]}:\n{err}")
  for f in failures:
    print(f"error: {f}", file=sys.stderr)
  if failures:
    raise SystemExit("re-export the patch series against the new pins "
                     "(DENEXT.md) and dispatch again")
  print("denext/patches/v8 and denext/patches/build apply")

  raw = run(["git", "log", "--format=%H%x00%ct%x00%B%x1e",
             f"{old_sha}..{new_sha}"], cwd=v8, quiet=True).stdout
  merge_list = parse_log(raw)
  tag_time = datetime.datetime.fromtimestamp(
    int(run(["git", "show", "-s", "--format=%ct", new_sha], cwd=v8,
            quiet=True).stdout.strip()), datetime.timezone.utc)
  tag_date = tag_time.date().isoformat()
  first = first_newer_tag(raw)
  lag = lag_days(first[1], now) if first else None
  if lag is not None:
    print(f"the first tag past the pin ({first[0]}) is {lag} days old "
          f"(the deno fork's gate allows {PATCH_LAG_DAYS})")

  old_crate = crate_version(read("Cargo.toml"))
  new_crate = bump_crate_version(old_crate)
  old_tag, tag = release_tag(old_crate), release_tag(new_crate)
  notes_path = f"denext/release-notes/{tag}.md"
  tools_win = dict((p, n) for p, _, n in moved).get("tools/win")
  if tools_win and os.environ.get("GITHUB_ACTIONS") == "true":
    sys.exit(f"tools/win moves to {tools_win}: release-denext.yml's "
             "TOOLS_WIN_REV must move with it, and the Actions token can't "
             "push a workflow file. Run tools/denext_patch_bump.py locally "
             "(gh authenticated with the workflow scope).")
  edits = {
    "Cargo.toml": bump_cargo_toml(read("Cargo.toml"), old_crate, new_crate),
    "Cargo.lock": bump_cargo_lock(read("Cargo.lock"), old_crate, new_crate),
    "README.md": bump_readme(read("README.md"), new_version),
    notes_path: release_notes(old_version, new_version, new_crate, branch,
                              tag_date, merge_list, header_changes, moved),
    "DENEXT.md": insert_denext_section(
      read("DENEXT.md"),
      denext_md_section(tag, old_version, new_version, old_sha, new_sha,
                        branch, tag_date, new_crate, merge_list,
                        header_changes, moved)),
  }
  if tools_win:
    # The default tag isn't moved by every bump (see 4.): replace the one
    # the workflow has.
    wf = read(RELEASE_WORKFLOW)
    wf_tag = re.search(r"^\s+default: (v\S+-denext\.\d+)$", wf, re.M)
    edits[RELEASE_WORKFLOW] = bump_release_workflow(
      wf, wf_tag.group(1) if wf_tag else old_tag, tag, tools_win)
  body = pr_body(tag, old_version, new_version, lag, merge_list,
                 header_changes, moved, notes_path)
  title = f"denext: V8 {new_version} (crate {new_crate})"
  if args.dry_run:
    print(f"\n--dry-run: nothing written. The bump onto {base} would set:")
    print(f"  v8 -> {new_sha}")
    for path, _, new in moved:
      print(f"  {path} -> {new}")
    for path in edits:
      print(f"  edit {path}")
    print(f"\n{notes_path}:\n{edits[notes_path]}")
    print(f"PR: {title}\n\n{body}")
    return 0

  head_branch = f"denext/v8-{new_version}"
  run(["git", "checkout", "-b", head_branch])
  for path, text in edits.items():
    write(path, text)
  # Gitlinks move in the index only: the submodules need no checkout.
  for path, sha in [("v8", new_sha)] + [(p, n) for p, _, n in moved]:
    run(["git", "update-index", "--cacheinfo", f"160000,{sha},{path}"])
  run(["git", "add", "--", *edits.keys()])
  run(["git", "commit", "--quiet", "-m", f"{title}\n\n{body}"])
  run(["git", "push", "--force", "origin", f"HEAD:refs/heads/{head_branch}"])
  open_prs = json.loads(
    run(["gh", "pr", "list", "--state", "open", "--base", base, "--head",
         head_branch, "--json", "number"]).stdout or "[]")
  if open_prs:
    run(["gh", "pr", "edit", str(open_prs[0]["number"]), "--title", title,
         "--body", body])
  else:
    run(["gh", "pr", "create", "--base", base, "--head", head_branch,
         "--title", title, "--body", body])
  return 0


if __name__ == "__main__":
  sys.exit(main(sys.argv[1:]))
