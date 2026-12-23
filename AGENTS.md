# AGENTS

## Vision first (required)

Before you read code, edit files, or plan a change, read the project vision:

**`docs/breakdown/00-intent/intent.md`**

It states why this repository exists, what it commits to, and what it refuses to
become. It is the first document to read, not a reference of last resort.

- Read it in full before making any change to code, tests, docs, or artifacts.
- Judge every proposed change against it. If a change conflicts with the vision,
  its commitments, goals, or non-goals, stop and surface the conflict; do not
  implement it silently.
- If the work shows the long-term direction is wrong, change the vision
  deliberately first, then the code. Never let the repository drift away from
  its stated intent.

## Rules

1. **Don't assume. Surface tradeoffs.** If a contract is ambiguous, stop and say
   so rather than picking a behaviour silently.
2. **Minimum code that solves the problem.** Nothing speculative.
3. **Touch only what you must.** Clean up only your own mess.
4. **Define success criteria and verify.**

## Repository Focus

`pyssp_sysml` generates SSP artifacts (SSD, SSV, SSM, analysis descriptor,
packaged SSP) and SysML from a SysML v2 architecture or an SSD, and syncs SSD
wiring edits back into SysML. The interchange artifact (SSD/SSV/SSM/SSP) is the
library boundary; the CLI is the public surface for other projects.

- The SysML dialect, parser and IR belong to `pycps_sysml`; this package
  consumes them and never imports `sysmlpy`. FMI artifacts belong to
  `pyfmi_interfaces`.
- Code lives under `src/pyssp_sysml/`; `pyssp_sysml.cli:main` is the `pyssp`
  console script, and the package `__init__` is the public Python surface.
- Current state, intent, and modeling conventions live in `docs/breakdown/`; the
  code is the source of truth when the two disagree.
- Consumer layering (FMU producers and orchestrators) is documented in
  `docs/building-on-pyssp-sysml.md`; keep it in sync with the public surface.
- This is also a test and experiment repo: keep it easy to extend.

## Hard constraints

- **The artifact is the library boundary.** Cross-project interchange is the
  SSD, SSV, SSM, or SSP artifact. A Python consumer uses only documented public
  functions; parser internals and schema bindings do not cross.
- **Standalone artifact APIs stay standalone.** Public generators and new
  artifact builders take explicit domain inputs and destinations through native
  `Path` objects. New builders return `Path` or `list[Path]`. They never import
  or expose `BuildNode`, `BuildContext`, or `ArtifactReceipt` and never own
  registry, rank, handles, or entry-point concerns. Standalone APIs must be
  usable without importing `pycps_build`. The current
  `pyssp_sysml.builder:SspBuilder` is the existing graph-adapter exception, not
  a pattern for new APIs. Put any new `pycps_build` integration in a separate
  local graph adapter.
- **The SysML dialect is not owned here.** Parsing, the IR, the marker roles,
  the parameter dialect and selection resolution come from `pycps_sysml`.
  Nothing under `src/` imports `sysmlpy`; `tests/test_module_layout.py` enforces
  both rules.
- **The moved packages stay shims.** `pyssp_sysml.{model,core,metadata,
  parameters}` re-export `pycps_sysml` and hold no logic; no removal release is
  scheduled. New code imports `pycps_sysml` directly.
- **SSP XML object handling belongs to `pyssp_standard`.** Do not duplicate
  it.
- **Generated SysML is deliberately minimal.** Only SSD information with a
  documented SysML representation is emitted; the rest is carried as typed FMU
  metadata or `pyssp_*` control attributes and preserved on regeneration.
- **Round-trip limits are explicit.** The documented fidelity limits are not to
  be presented as full round-trip.

## Code guidelines

- Prefer readability, agility, and clear behavior over minimal diffs.
- Keep changes focused, but do not avoid a small refactor that makes the code
  easier to understand or test.
- Prefer small modules with clear responsibilities; factor reusable behavior
  into focused helpers instead of letting one file accumulate unrelated
  concerns.
- Avoid abstraction for its own sake, but bias toward a code disposition that
  keeps future experiments easy to extend.
- Avoid thin shims or wrappers when adopting legacy code if inlining is
  reasonable.
- Preserve user changes in a dirty worktree; never revert unrelated edits.

## Conventions

- Current state and intent live in `docs/breakdown/`; modeling conventions
  live there too. When code and docs disagree, the code wins and the
  documentation is updated.
- When behavior changes, update or add tests close to the affected code.
- Prefer test-local model setup over large shared fixtures unless the fixture is
  the contract under test; favor small, explicit tests that isolate one behavior
  at a time.
- When asserting generated artifacts, use concise summaries or normalized text
  so failures stay readable.
- Keep docs aligned with the actual CLI, file layout, and dependency setup.

## Environment

- Python >= 3.11.
- Development: `python3 -m venv venv`, then `pip install -r
  requirements-dev.txt` and `pip install -e .`; this installs a sibling
  `pyssp_standard_exp` checkout when one is present.
- Tests: `./venv/bin/python -m pytest -q`; inspect the implementation first and
  prefer `rg` for search.
- Lint: `ruff check src tests`; `pyproject.toml` holds the ruff configuration
  (`E4`, `E7`, `E9`, `F`).
