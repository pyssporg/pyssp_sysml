# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `generate_ssp_from_architecture` packages an already-loaded `Architecture`
  without reparsing, with the same generation options and guards as
  `generate_ssp` apart from source loading and `includes`.
- Both SSP generators accept `source_fmu_root` as a read-only fallback after
  `fmu_root`, with root-escape checks and absolute prebuilt source support.
- Optional `publication_root` rejects any resolved FMU source that overlaps the
  destination an orchestrator will publish, before writing the SSP archive.
- `generate_ssp_from_architecture(resolve_selections=False)` accepts an
  architecture already selected by the build graph without repeating selection,
  while retaining selection/configuration provenance.

### Changed

- `SspBuilder` assembles from the graph-selected `BuildContext.architecture`
  without resolving its selections again; it no longer requires
  `architecture_path` or forwards `includes`. It resolves generated FMUs from
  `context.output_dir` before prebuilt FMUs from `context.fmu_root`;
  `context.outputs` never supplies FMU sources.

## [0.7.0] - 2026-11-24

### Added

- `pyssp validate` reports dialect problems, FMU interface names, and an
  optional `fmu_meta.implementation` mismatch without writing an artifact. Its
  `--base-index` option checks parameter arrays against the indices the
  generator will emit.
- `pyssp_sysml.check_fmu_interfaces` compares every leaf component's expected
  SSD connector names with its FMU's `variable_names`, taking the same
  `base_index` as the generator.

### Changed

- Rename the distribution and import package to `pyssp_sysml`; the console
  script stays `pyssp`.
- `generate sysml` and `sync ssd` mark a synthesized component that receives
  `fmu_meta` as `:> FmuModel` and declare the marker locally; components
  without metadata stay unmarked.
- Project the model before emitting SSP artifacts.
- Depend on the `pycps_sysml` v0.4.0 release asset, which carries the new
  `pyssp-sysml-definitions` dependency.

### Fixed

- `analysis.json` includes the experiment tolerance when authored.

## [0.5.0] - 2026-11-09

### Added

- Accept definition roots and merge the core definitions when loading a model.

### Changed

- Handle parameter `base_index` across the SSP artifacts and the CLI.
- Remove the vendored `pyssp_standard_exp` submodule; consume it as a
  release wheel.
- Add a `CHANGELOG.md`, split `requirements-dev.txt`, and refresh the docs.

