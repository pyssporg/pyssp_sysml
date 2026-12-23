---
id: INFO-008
type: info
title: Module map
summary: pyssp_sysml keeps artifact wrappers, parser-free emitters, the projection stage, and SSD-to-SysML synthesis; the dialect and IR are pycps_sysml shims.
date: 2026-11-05
status: current
---

# Module map

`src/pyssp_sysml/` is an SSP-artifact package. The package root exposes only
`__init__.py` and `cli.py`.

```text
src/pyssp_sysml/
├── __init__.py      canonical public surface: 9 generator functions plus check_fmu_interfaces
├── cli.py           `pyssp` entrypoint
├── builder.py       current SspBuilder graph adapter for pycps_build
├── artifacts/       analysis.py preflight.py ssd.py ssm.py ssp.py ssv.py
├── projection/      model.py parts.py system.py: the only pycps consumer
├── emit/            ssd.py ssv.py ssm.py ssp.py analysis.py: parser-free writers, not pycps_build builders
├── sysml/           generate.py sync.py
├── core/            paths.py (real); the rest are shims
├── metadata/        shims
├── model/           shims
└── parameters/      synthesis/ (real); the rest are shims
```

The dialect, IR, names, exporter, variation, markers, parameter resolution,
selection, constraints, and role/dialect policies belong to `pycps_sysml`
0.4.0, which pins `sysmlpy==0.96.4` itself (`INFO-031`, `AD-004`).

Only two regions below the moved packages still hold code:

- `core/paths.py`, the build and default-path constants;
- `parameters/synthesis/` — `inputs.py`, `interfaces.py`, `application.py`,
  and `generation.py`, the only remaining `pyssp_standard`-touching dialect
  helper. `generation.py` holds `synthesize_parameter_dialect`.

Every other module below `model/`, `core/`, `metadata/`, and `parameters/` is a
re-export shim naming its `pycps_sysml` owner. The shims keep old
`pyssp_sysml.<package>` imports working; no removal release is scheduled.
`tests/test_module_layout.py` ratchets them to a docstring plus one import and
is the static gate (`TEST-002`).

Dependencies are three direct-URL wheels: `pycps-sysml` 0.4.0,
`pycps_build` 0.2.0, and `experimental-pyssp-standard` (`INFO-020`,
`pyproject.toml:23`). `sysmlpy` is transitive, never imported here.
`pycps_build` remains required despite the standalone-first candidate.

`builder.py` currently holds the only SSP graph adapter. Its `SspBuilder`
imports `BuildNode`, `BuildContext`, and `ArtifactReceipt`
(`src/pyssp_sysml/builder.py:12`), implements graph rank and handles, and
returns an SSP receipt (`src/pyssp_sysml/builder.py:24`,
`src/pyssp_sysml/builder.py:36`). This is the existing exception, not a template
for standalone artifact builders. Any new graph integration belongs in a
separate local adapter.

Public functions: `build_ssd`, `generate_ssd`, `generate_parameter_sets`,
`generate_parameter_mappings`, `generate_analysis`, `generate_ssp`,
`generate_ssp_from_architecture`, `generate_sysml_from_ssd`,
`sync_sysml_from_ssd`, and `check_fmu_interfaces`. Each path-based generator
takes keyword-only `includes` for `pycps_sysml.load(model, *includes)`; an empty
sequence is the default and `--core-definitions` is off (`INFO-032`,
`INFO-021`). `generate_ssp_from_architecture` instead consumes an already-loaded
`Architecture` without reparsing. `emit/fmu_resources.py`
owns the shared FMU source resolution that `ssp.py` and
`artifacts/preflight.py` use; preflight holds the read-only interface check
behind `pyssp validate`.
