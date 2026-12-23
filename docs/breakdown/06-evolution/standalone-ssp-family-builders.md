---
id: IMP-018
type: imp
title: Standalone SSP-family builders
summary: Proposes standalone SSP-family builders plus a separate graph adapter; the current SspBuilder still implements the pycps_build contract.
date: 2026-12-22
status: suggested
---

# Standalone SSP-family builders

## Purpose

Maintainers selecting the builder boundary use this candidate to keep
standalone artifact APIs independent of pycps_build; without it, receipt
coupling becomes the pattern for every SSP-family builder.

---

Create standalone `SspBuilder`, `SsdBuilder`, `SsvBuilder`, and `SsmBuilder`
classes in `pyssp_sysml`. Each accepts explicit domain inputs and destinations
and returns `Path` or `list[Path]`. None imports `BuildNode`, `BuildContext`, or
`ArtifactReceipt`, and none owns registration, rank, handles, or entry-point
behavior. When this candidate is selected, the existing `SspBuilder` name moves
to the standalone API rather than retaining its current graph signature.

A proposed local `SspGraphAdapter` alone adapts the standalone SSP builder to
`pycps_build`. It preserves the existing `ssp` entry-point id, graph claiming,
archive behavior, and receipt. This split gives graph orchestration one
adaptation point instead of teaching every artifact API about orchestration.
Standalone use does not require `pycps_build`; the current required dependency
(`pyproject.toml:23`) therefore needs a deliberate packaging change, not a
claim that it is already optional.

- Now: `SspBuilder` imports all three graph types
  (`src/pyssp_sysml/builder.py:12`), implements rank and handles
  (`src/pyssp_sysml/builder.py:24`, `src/pyssp_sysml/builder.py:32`), and returns
  a receipt (`src/pyssp_sysml/builder.py:52`). The emitter's `build_ssp` is
  instead a parser-free writer (`src/pyssp_sysml/emit/ssp.py:131`).
- Dependency: the `ssp` entry point targets `SspBuilder` (`pyproject.toml:38`),
  and `pyssp_workflow` imports and instantiates it directly
  (`../pyssp_workflow/src/pyssp_workflow/authoring/registry.py:16`,
  `../pyssp_workflow/src/pyssp_workflow/authoring/registry.py:35`). Selection
  must retarget both to the adapter while preserving graph behavior.
- Rejected: the earlier multi-receipt and directory-receipt proposals and any
  `pycps_build` contract extension for this candidate's multi-output adaptation
  are rejected because they deepen coupling instead of isolating it.
- Done when: all four standalone builders return documented native paths
  without graph imports, standalone install and use succeed without
  `pycps_build`, and the adapter alone owns graph adaptation. Existing graph
  and downstream tests must pass after import retargeting, with behavior
  unchanged.
