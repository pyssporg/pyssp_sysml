# Building on pyssp_sysml

Status: current for `pyssp_sysml` 0.6.1. The code and `docs/breakdown/` are
the source of truth.

## The important part

`pyssp_sysml` is the last build step. It reads one SysML v2 architecture and
packages an `.ssp` from FMUs that already exist on disk. Its public generators
are standalone: they accept explicit domain inputs and native paths without
exposing `BuildNode`, `BuildContext`, or `ArtifactReceipt`. Direct generation
is therefore separate from graph orchestration. The current `ssp` entry point,
`pyssp_sysml.builder:SspBuilder`, is the existing graph-adapter exception; it
wraps `generate_ssp_from_architecture` for the `pycps_build` contract. It is not
a pattern for new artifact APIs. Any new `pycps_build` integration belongs in a
separate local graph adapter, and assembly itself never calls a builder.

A library that builds FMUs must respect three facts:

1. The part definition name is the component identity and the archive resource
   name, `resources/<PartDefinition>.fmu`.
2. FMU variable names must match the SysML ports and attributes that become SSD
   connectors.
3. `fmu_meta.source` points at the built `.fmu` file or extracted FMU directory;
   relative paths resolve against `fmu_root`, then the optional read-only
   `source_fmu_root`. Absolute paths are used directly.

Everything else is layering: producers run before assembly, orchestrators
sequence them, and no layer imports a later one.

**Order is fixed:** all leaf FMUs exist before `generate_ssp` runs. Assembly
never calls a builder and never treats a missing FMU as a successful build.

The same architecture feeds both phases, but the two readers want different
things from it. The producer decides what to build; the assembler decides how
to wire and package. A model must satisfy both contracts, and producer
requirements may go beyond what assembly needs.

Do not extend `FmuMetadata` (its schema is canonical in
`pycps_sysml_definitions/src/pycps_sysml_definitions/core.sysml`; extra members
are rejected). Do not add graph registry concerns to standalone artifact APIs:
`pycps_build` owns the graph builder contract, registry, and planner. The
current graph-adapter exception is `SspBuilder`
(`pyssp_sysml.builder:SspBuilder`, id `ssp`), registered in the
`pyssp.builders` entry-point group; it wraps `generate_ssp_from_architecture`
for `SspModel` definitions (excluding the bare marker) and returns an
`ArtifactReceipt` of kind `ssp`. It uses `BuildContext.architecture` directly,
without `architecture_path` or `includes`. The `pycps_build` graph has already
resolved `context.selections` into that architecture; the builder therefore
passes `resolve_selections=False` and forwards selections/configuration only for
archive provenance. Path-based `generate_ssp` still resolves authored selections.
FMU locations come only from
`fmu_meta.source`: `context.output_dir` is the primary root for generated FMUs
and `context.fmu_root` is the read-only prebuilt fallback. Include-only prebuilt
FMUs therefore need no build node or staging copy. `context.outputs` and FMI/FMU
receipts are never FMU sources. If the orchestrator supplies the generic
`context.publication_root`, assembly rejects every metadata-resolved source that
overlaps it before creating an archive, protecting absolute paths and fallback
symlink targets that have no receipt. Its default `None` adds no restriction.
The assembly seam itself remains the CLI plus files.

## One-way layering

```text
pycps_sysml            dialect: parse, IR, markers, policies
  |-- pyfmi_interfaces      FMI artifacts
  `-- pyssp_sysml      SSP-family assembly
FMU producers           pyfmi_csv, pyfmi_scenario, project builders
orchestrators           pyssp_workflow, build scripts, CI
```

- Imports and data point one way. `pyssp_sysml` never imports a producer or an
  orchestrator; producers read the model through `pycps_sysml`, not through
  `pyssp_sysml` internals.
- Layers exchange artifacts, not objects: a built `.fmu` into assembly; SSD,
  SSV, SSM, SSP out of it.
- Ecosystem vocabulary lives in `pycps_sysml` (via `RolePolicy`,
  `DialectPolicy`, `ControlAttributes`). Never re-declare a marker in an
  implementer.

Phases: model (`.sysml`) -> FMU (`<Part>.fmu`) -> assembly (`.ssp`) -> run and
judge. Each phase is idempotent and reads only earlier outputs. Phase 1 must
finish for every leaf FMU before phase 2 starts. Assembly is terminal for the
build.

## Two views of one architecture

An FMU producer and the assembler read the same `.sysml` files for different
purposes:

- the producer needs the parts it must build, their interfaces, and the data
  that drives the build (CSV path, source model, tags);
- the assembler needs the composition, connections, parameter bindings, and
  `fmu_meta.source`.

The model must satisfy both. Producer requirements can be stricter than the
system's, and they can use part-type markers, parameter interfaces, or producer
config. The assembler does not enforce them, and a producer must not rely on
packaging to catch a missing build input. A producer may select only the part
definitions it builds; it does not need the final composition to be complete or
selected.

## Producer obligations

- Emit an FMU whose variable names match the SysML ports and attributes that
  become SSD connectors.
- Put generated FMUs at `<output_dir>/<fmu_meta.source>` for builder-led
  assembly. Prebuilt FMUs can remain under `context.fmu_root` (the SSP API's
  `source_fmu_root`). A declared source missing from both roots is an error that
  lists both candidates; a leaf with no source is a design placeholder, not a
  shippable leaf in a built archive.
- Do not rename the part definition to control the file name. The archive name
  is derived (`pycps_sysml/core/fmi_helpers.py:15`).
- Set `implementation` to `CoSimulation` or `ModelExchange`; it is validated
  against the FMU.
- A part with subparts cannot also be an FMU component.

Assembler guarantees: SSD `Component/@source` is always
`resources/<PartDefinition>.fmu` (the authored path never appears); a declared
FMU file or extracted directory is copied into the archive without modifying a
prebuilt source. Both roots reject lexical `..` escapes; the primary root also
rejects symlink escapes, while the read-only fallback may follow explicit
symlinks to external sources. `generate ssp` always rebuilds the SSD from SysML,
so external SSD edits need `pyssp sync ssd` first.

## Role landing

The role vocabulary — build metadata, initialization configuration, runtime
signal — and the carrier that means each are defined in
`pycps_sysml_definitions` `docs/roles.md` (short contract in `core.sysml`);
`pycps_sysml` implements recognition. This guide states only how each role
lands in the artifacts.

| role | artifact landing |
|---|---|
| build metadata | `ssd:Component/@source`, `@implementation`, `ssd:DefaultExperiment`; never a connector or an FMI variable |
| initialization | SSD `kind="parameter"` connectors, SSV values, SSM bindings; FMI `causality="parameter"`, `variability="fixed"` |
| runtime | SSD `kind="input"`/`"output"` connectors; FMI `causality="input"`/`"output"` |

- Metadata is build-time only. It never propagates and never becomes a wire
  field; `fmu_meta.source` is an authoring path the assembler resolves and
  rewrites to `resources/<PartDefinition>.fmu`.
- Parameters are initialization configuration. The dialect has no
  runtime-tuning marker: a producer that must keep a value tunable expresses it
  in its own FMI `variability`, not by adding a SysML attribute.
- Ports are runtime information. A port must not reach `ParameterInterface`
  unless it carries initialization values, and the interface port is found
  under the reserved usage name `parameters` (`.parameters` in binds). Any
  other name is a validation error, because every exporter would otherwise skip
  it silently.

## Where producer data may live

An exported component may carry only control attributes, one `FmuMetadata`
attribute, an `SspMetadata` attribute, and parameter-set usages. Anything else
is rejected as a flat parameter attribute
(`pycps_sysml/parameters/dialect/composition.py:472`). Three legal places:

1. **Part-type marker** for discovery:

   ```sysml
   part def CsvComponent;
   part def CsvSource :> CsvComponent { attribute fmu_meta : CsvSourceFmu; }
   ```

2. **Parameter interface** for initialization values the SSP carries to run
   time:

   ```sysml
   port def CsvSourceParameters :> ParameterInterface {
     attribute csv_path : String;
   }
   part def CsvSource { in port parameters : CsvSourceParameters; }
   ```

3. **Producer config** for build-only data. Key it by part name; do not add a
   SysML attribute.

`FmuMetadata`'s schema is canonical in
`pycps_sysml_definitions/src/pycps_sysml_definitions/core.sysml`; extra members
are rejected (`pycps_sysml/metadata/fmu_metadata.py:141`). There is no
annotation channel: a "tag" is a typed definition or a part-type marker.

## Prebuilt-first is the contract

Build every FMU, then package:

```bash
# producer wrote build/fmus/<PartDefinition>.fmu for every leaf
# model declares fmu_meta.source = "build/fmus/<PartDefinition>.fmu"
pyssp generate ssp --architecture model --composition System \
  --output build/System.ssp --fmu-root .
```

Exception: design-first, only when the FMU build truly depends on the assembled
structure:

```bash
pyssp generate ssp ...   # empty Component/@source, warning, no resource
```

```python
# ... build the FMUs ...
with SSP(path, mode="a") as ssp:
    ssp.attach_fmu("source", fmu)
```

This is an explicit exception to the prebuilt rule, for exploratory models. A
delivered archive must have every FMU attached and pass validation.

## Public surface

Exported (`src/pyssp_sysml/__init__.py:13`): `build_ssd`,
`check_fmu_interfaces`, `generate_ssd`, `generate_parameter_sets`,
`generate_parameter_mappings`, `generate_ssp`,
`generate_ssp_from_architecture`, `generate_analysis`, `generate_sysml_from_ssd`,
`sync_sysml_from_ssd`; the `pyssp` CLI; artifact
schemas through `pyssp_standard`. The current graph-adapter exception is
`pyssp_sysml.builder:SspBuilder` (id `ssp`), loaded lazily through the
`pyssp.builders` entry-point group rather than imported by `__init__`.
Standalone builder classes are candidates, not part of the current public API.

Gates: `pyssp validate --architecture ... --composition ...` checks the model
and built FMU interfaces without writing; `check_fmu_interfaces(...)` reports
all problems in one pass.

Not public: private helpers (`_collect_fmu_resources`, `_connector_name`),
`SSP_POLICY`, unexported `src/` names other than the entry-point target
`builder.py`, and the `pyssp_sysml.{model,core,metadata,parameters}` shims
(kept for old imports; new code imports `pycps_sysml`).

## Anti-patterns

- Editing the `.ssp` zip instead of `SSP.attach_fmu`.
- Extending `FmuMetadata` or adding `pyssp_*` attributes in an implementer.
- Importing `pyssp_sysml` internals to read a model; use `pycps_sysml.load()`.
- A producer writing SSD/SSV/SSP XML itself instead of using `pyssp_standard`.
- Putting a graph-adapter call inside `generate_ssp`, or graph orchestration
  inside a standalone generator. The current `SspBuilder` graph adapter wraps
  `generate_ssp_from_architecture`; assembly never calls it.
- Shipping an archive built with `--allow-missing-fmus`.
- Renaming a part to control the resource name.

## Checklist

1. Read this guide and the target repo's `AGENTS.md`.
2. Depend on `pycps_sysml`; call `pyssp_sysml` only through its public API,
   else exchange files with the CLI.
3. Mark parts with a defined part-type marker. Run-time values go on a
   `ParameterInterface`; build-only values stay in your config.
4. Build every leaf FMU before assembly. Emit `<PartDefinition>.fmu` matching
   the port names.
5. Prove it: load the model, build the FMUs, run `generate_ssp`, assert
   `resources/<PartDefinition>.fmu` exists for every leaf and validates.
6. Register `pycps_build` graph adapters and FMU-producer builders through
   `pyssp.builders` entry points; add no second discovery or plugin layer.
   Standalone SSP-family builders do not inherit that graph contract.

## For agents

- `repos/<name>` is its own repo: commit there, then bump the pin in the
  superproject.
- Read the target repo's `AGENTS.md` and `docs/breakdown/00-intent/intent.md`.
- Ownership: dialect `pycps_sysml`, FMI `pyfmi_interfaces`, assembly and
  SSD-to-SysML `pyssp_sysml`.
- Gates: `ruff check src tests` and `python -m pytest -m "not slow"`. Do not
  hand-edit product-breakdown registers.
- Code wins over this guide; update both together.
