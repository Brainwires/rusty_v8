#!/usr/bin/env python3
# Copyright 2026 the Denext authors. MIT license.
"""Tests for denext_patch_bump.py's pure parts: versions and the target
check, the crate and tag bumps, the file edits, DEPS pins, the merge log and
the 14-day lag. No network, no git.

Usage: python3 -I tools/denext_patch_bump_test.py
"""

import datetime
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
  "denext_patch_bump", os.path.join(HERE, "denext_patch_bump.py"))
bump = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bump)

UTC = datetime.timezone.utc

HEADER = """\
#define V8_MAJOR_VERSION 15
#define V8_MINOR_VERSION 8
#define V8_BUILD_NUMBER 62
#define V8_PATCH_LEVEL 91
"""


def record(sha, when, message):
  return f"{sha}\x00{int(when.timestamp())}\x00{message}\x1e\n"


# `git log --format=%H%x00%ct%x00%B%x1e 15.8.62.84..15.8.62.91`, newest first.
LOG = "".join([
  record("db963f4202f1e24069ef3a2b554cf0dfad110756",
         datetime.datetime(2026, 12, 3, 9, 0, tzinfo=UTC),
         "Version 15.8.62.91\n"),
  record("801803f8bfe1111111111111111111111111111111",
         datetime.datetime(2026, 12, 3, 8, 0, tzinfo=UTC),
         "[M158] [execution] Skip building error messages on termination\n\n"
         "Bug: 588253942\nFixed: chromium:591216060, 588253942\n"),
  record("aaaaaaaaaa2222222222222222222222222222222",
         datetime.datetime(2026, 11, 18, 9, 0, tzinfo=UTC),
         "Version 15.8.62.85\n"),
  record("9c8edb4fdb93333333333333333333333333333333",
         datetime.datetime(2026, 11, 18, 8, 0, tzinfo=UTC),
         "Merged: PPC/s390: [osr] Recheck the deoptimization mark\n\n"
         "Bug: None\n"),
])

DEPS = """
vars = {
  'chromium_url': 'https://chromium.googlesource.com',
  'partition_alloc_version': '%s',
}
deps = {
  'build':
    Var('chromium_url') + '/chromium/src/build.git' + '@' + '%s',
  'third_party/partition_alloc': {
    'url': Var('chromium_url') + '/chromium/src/base/allocator/partition_allocator.git@' + Var('partition_alloc_version'),
    'condition': 'not build_with_chromium',
  },
  'tools/win':
    Var('chromium_url') + '/chromium/src/tools/win' + '@' + '%s',
  'third_party/llvm-libclang': {
    'dep_type': 'gcs',
    'bucket': 'chromium-browser-clang',
    'objects': [],
  },
  'third_party/not-a-submodule':
    Var('chromium_url') + '/x.git' + '@' + '%s',
}
"""
A, B, C, D = ("a" * 40, "b" * 40, "c" * 40, "d" * 40)


class Versions(unittest.TestCase):
  def test_v8_version(self):
    self.assertEqual(bump.v8_version(HEADER), "15.8.62.91")
    self.assertIsNone(bump.v8_version("#define V8_MAJOR_VERSION 15\n"))

  def test_branch_and_milestone(self):
    self.assertEqual(bump.branch_of("15.8.62.91"), "15.8")
    self.assertEqual(bump.milestone_of("15.8.62.91"), 158)
    self.assertEqual(bump.milestone_of("16.0.1.2"), 160)
    with self.assertRaises(ValueError):
      bump.branch_of("15.8")

  def test_check_target(self):
    self.assertIsNone(bump.check_target("15.8.62.84", "15.8.62.91"))
    self.assertIsNone(bump.check_target("15.8.62.91", "15.8.62.91"))
    self.assertIn("by hand", bump.check_target("15.8.62.91", "16.0.10.1"))
    self.assertIn("older", bump.check_target("15.8.62.91", "15.8.62.9"))
    # numeric, not lexical
    self.assertIsNone(bump.check_target("15.8.62.9", "15.8.62.10"))

  def test_crate_bump_and_tag(self):
    self.assertEqual(bump.bump_crate_version("158.0.0+denext.1"),
                     "158.0.0+denext.2")
    self.assertEqual(bump.bump_crate_version("158.0.0+denext.9"),
                     "158.0.0+denext.10")
    self.assertEqual(bump.release_tag("158.0.0+denext.2"), "v158.0.0-denext.2")
    with self.assertRaises(ValueError):
      bump.bump_crate_version("158.0.0")


class Edits(unittest.TestCase):
  def test_cargo_files(self):
    toml = '[package]\nname = "v8"\nversion = "158.0.0+denext.1"\n'
    self.assertIn('version = "158.0.0+denext.2"',
                  bump.bump_cargo_toml(toml, "158.0.0+denext.1",
                                       "158.0.0+denext.2"))
    lock = ('[[package]]\nname = "v7"\nversion = "158.0.0+denext.1"\n\n'
            '[[package]]\nname = "v8"\nversion = "158.0.0+denext.1"\n')
    out = bump.bump_cargo_lock(lock, "158.0.0+denext.1", "158.0.0+denext.2")
    # only the v8 package moves
    self.assertIn('name = "v7"\nversion = "158.0.0+denext.1"', out)
    self.assertIn('name = "v8"\nversion = "158.0.0+denext.2"', out)

  def test_readme_and_workflow(self):
    readme = "# R\n\nV8 Version: 15.8.62.84 (Brainwires security line)\n"
    self.assertIn("V8 Version: 15.8.62.91 (Brainwires",
                  bump.bump_readme(readme, "15.8.62.91"))
    wf = ("  TOOLS_WIN_REV: " + A + "\n"
          "      tag:\n        default: v158.0.0-denext.1\n")
    self.assertEqual(
      bump.bump_release_workflow(wf, "v158.0.0-denext.1", "v158.0.0-denext.2"),
      wf.replace("denext.1", "denext.2"))
    moved = bump.bump_release_workflow(wf, "v158.0.0-denext.1",
                                       "v158.0.0-denext.2", tools_win=B)
    self.assertIn("TOOLS_WIN_REV: " + B, moved)
    with self.assertRaises(ValueError):
      bump.bump_release_workflow(wf, "v1.0.0-denext.1", "v1.0.0-denext.2")

  def test_denext_section_goes_first(self):
    text = "# Title\n\nIntro.\n\n## `v158.0.0-denext.1`: V8 x\n\nold\n"
    out = bump.insert_denext_section(text, "## `v158.0.0-denext.2`: V8 y\n\n")
    self.assertLess(out.index("denext.2"), out.index("denext.1"))
    self.assertTrue(
      out.startswith("# Title\n\nIntro.\n\n## `v158.0.0-denext.2`"))


class Deps(unittest.TestCase):
  def test_pins(self):
    pins = bump.deps_pins(DEPS % (A, B, C, D))
    self.assertEqual(pins["build"], B)
    # a Var() revision is resolved
    self.assertEqual(pins["third_party/partition_alloc"], A)
    self.assertEqual(pins["tools/win"], C)
    # a GCS entry has no git pin
    self.assertNotIn("third_party/llvm-libclang", pins)

  def test_deps_runs_without_builtins(self):
    with self.assertRaises(Exception):
      bump.deps_pins("deps = {'x': open('/etc/passwd').read()}")

  def test_moved_submodules(self):
    paths = bump.submodule_paths(
      '[submodule "v8"]\n\tpath = v8\n'
      '[submodule "build"]\n\tpath = build\n'
      '[submodule "tools/win"]\n\tpath = tools/win\n'
      '[submodule "third_party/partition_alloc"]\n'
      '\tpath = third_party/partition_alloc\n')
    self.assertEqual(paths, ["v8", "build", "tools/win",
                             "third_party/partition_alloc"])
    old = bump.deps_pins(DEPS % (A, B, C, D))
    # unchanged DEPS: nothing moves
    self.assertEqual(
      bump.moved_submodules(old, old, paths, {"build": B, "tools/win": C}), [])
    # build and partition_alloc move; a non-submodule entry is ignored
    new = bump.deps_pins(DEPS % (D, A, C, B))
    self.assertEqual(
      bump.moved_submodules(old, new, paths, {
        "build": B, "tools/win": C, "third_party/partition_alloc": A}),
      [("build", B, A), ("third_party/partition_alloc", A, D)])
    # a gitlink already at the new pin does not move again
    self.assertEqual(
      bump.moved_submodules(old, new, paths, {
        "build": A, "tools/win": C, "third_party/partition_alloc": D}), [])


class Log(unittest.TestCase):
  def test_merges_oldest_first_without_version_commits(self):
    merges = bump.parse_log(LOG)
    self.assertEqual([m[0] for m in merges], ["9c8edb4fdb9", "801803f8bfe"])
    # Bug: None is no id; ids are deduplicated, `chromium:` dropped
    self.assertEqual(merges[0][2], [])
    self.assertEqual(merges[1][2], ["588253942", "591216060"])
    self.assertEqual(merges[1][3],
                     datetime.datetime(2026, 12, 3, 8, 0, tzinfo=UTC))
    self.assertEqual(bump.count_milestone(merges, 158), 1)

  def test_first_newer_tag_and_lag(self):
    version, when = bump.first_newer_tag(LOG)
    self.assertEqual(version, "15.8.62.85")
    self.assertEqual(when, datetime.datetime(2026, 11, 18, 9, 0, tzinfo=UTC))
    self.assertIsNone(bump.first_newer_tag(""))
    self.assertEqual(
      bump.lag_days(when, datetime.datetime(2026, 12, 2, 8, 0, tzinfo=UTC)),
      13)
    self.assertEqual(
      bump.lag_days(when, datetime.datetime(2026, 12, 3, 10, 0, tzinfo=UTC)),
      15)

  def test_pr_body_reports_the_gate(self):
    merges = bump.parse_log(LOG)
    body = bump.pr_body("v158.0.0-denext.2", "15.8.62.84", "15.8.62.91", 15,
                        merges, [], [],
                        "denext/release-notes/v158.0.0-denext.2.md")
    self.assertIn("for 15 days, past the deno fork's 14-day", body)
    self.assertIn(
      "- `801803f8bfe` [M158] [execution] Skip building error messages on "
      "termination (crbug 588253942, 591216060).", body)
    self.assertNotIn("Public headers changed", body)
    self.assertNotIn("DEPS", body)
    body = bump.pr_body("v158.0.0-denext.2", "15.8.62.84", "15.8.62.91", 3,
                        merges, ["include/v8-isolate.h"], [("build", A, B)],
                        "notes.md")
    self.assertIn("within the deno fork's 14-day", body)
    self.assertIn("**Public headers changed:** `include/v8-isolate.h`", body)
    self.assertIn("V8's `DEPS` moved `build` (aaaaaaaaaa -> bbbbbbbbbb)", body)

  def test_release_notes_and_section(self):
    merges = bump.parse_log(LOG)
    notes = bump.release_notes("15.8.62.84", "15.8.62.91", "158.0.0+denext.2",
                               "15.8", "2026-12-03", merges, [], [])
    self.assertTrue(notes.startswith(
      "V8 moves from 15.8.62.84 to **15.8.62.91**, a tag of "
      "`branch-heads/15.8` from 2026-12-03; the crate is `158.0.0+denext.2`. "
      "It adds 2 merges (1 of them [M158])"))
    self.assertIn("V8's `DEPS` moved no submodule.", notes)
    section = bump.denext_md_section(
      "v158.0.0-denext.2", "15.8.62.84", "15.8.62.91", A, B, "15.8",
      "2026-12-03", "158.0.0+denext.2", merges, [], [])
    self.assertTrue(section.startswith("## `v158.0.0-denext.2`: V8 15.8.62.91\n"))
    self.assertIn("(`aaaaaaaaaa`) to 15.8.62.91 (`bbbbbbbbbb`)", section)
    self.assertIn("The crate is `158.0.0+denext.2`.", section)


if __name__ == "__main__":
  unittest.main()
