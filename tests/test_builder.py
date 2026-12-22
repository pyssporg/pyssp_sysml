"""Tests for the default SSP builder and its ``pycps_build`` registration."""

from __future__ import annotations

import tomllib
import zipfile
from pathlib import Path

import pytest
from pycps_build.contract import (
    ArtifactReceipt,
    BuildContext,
    BuildNode,
    BuildScope,
    Builder,
)
from pycps_build.registry import BuilderRegistry, BuilderSelectionError
from pycps_sysml import core_definitions
from pycps_sysml.metadata.roles import SSP_MODEL_MARKER
from pycps_sysml.model import Architecture, load

import pyssp_sysml.artifacts.ssp as ssp_artifacts
from pyssp_sysml.builder import SspBuilder
from tests.fixture_files import fixture_text
from tests.testhelpers import write_model

PROJECT = Path(__file__).resolve().parents[1]

MODEL = """\
package Example {
  private import PysspCore::*;
  port def Signal {
    attribute x : Real;
  }
  part def Comp :> FmuModel {
    out port outSig : Signal;
  }
  part def System :> SspModel {
    part comp : Comp;
  }
}"""


def _load(tmp_path: Path, model: str = MODEL) -> tuple[Path, Architecture]:
    model_path = tmp_path / "model.sysml"
    write_model(model_path, model)
    architecture = load(model_path, core_definitions())
    return model_path, architecture


def _node(architecture: Architecture, name: str, scope: BuildScope) -> BuildNode:
    part = architecture.get_part_def(name)
    return BuildNode(
        key=architecture.stored_key(part),
        part_def=part,
        scope=scope,
    )


def _build_fmu(path: Path, origin: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "modelDescription.xml",
            fixture_text("generate-ssp/valid-model-description.xml"),
        )
        archive.writestr("origin.txt", origin)
    return path


def test_builder_id_is_ssp_and_satisfies_the_protocol() -> None:
    builder = SspBuilder()
    assert builder.id == "ssp"
    assert isinstance(builder, Builder)


def test_handles_only_ssp_model_definitions(tmp_path: Path) -> None:
    _path, architecture = _load(tmp_path)
    builder = SspBuilder()

    assert builder.handles(architecture.get_part_def("System"), architecture)
    assert not builder.handles(architecture.get_part_def("Comp"), architecture)
    assert not builder.handles(
        architecture.get_part_def(SSP_MODEL_MARKER), architecture
    )


def test_pyproject_declares_the_ssp_builder_entry_point() -> None:
    data = tomllib.loads((PROJECT / "pyproject.toml").read_text(encoding="utf-8"))

    assert data["project"]["entry-points"]["pyssp.builders"] == {
        "ssp": "pyssp_sysml.builder:SspBuilder"
    }
    assert (
        "pycps_build @ https://github.com/pyssporg/pycps_build/releases/"
        "download/v0.2.0/pycps_build-0.2.0-py3-none-any.whl"
    ) in data["project"]["dependencies"]


def test_build_writes_ssp_and_returns_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _path, architecture = _load(tmp_path)
    system = architecture.get_part_def("System")
    output_dir = tmp_path / "out"
    node = _node(architecture, "System", BuildScope.COMPOSITE)
    context = BuildContext(
        architecture=architecture,
        composition=architecture.stored_key(system),
        output_dir=output_dir,
    )
    project = ssp_artifacts.project_system
    projected = []

    def spy_project(loaded, system, **kwargs):
        projected.append(loaded)
        return project(loaded, system, **kwargs)

    def fail_load(*args, **kwargs):
        raise AssertionError("builder must not reload the architecture")

    monkeypatch.setattr(ssp_artifacts, "project_system", spy_project)
    monkeypatch.setattr(ssp_artifacts, "load", fail_load)

    with pytest.warns(UserWarning, match="FMU source is missing"):
        receipt = SspBuilder().build(node, context)

    assert projected == [architecture]
    assert receipt == ArtifactReceipt(
        kind="ssp",
        path=output_dir / "System.ssp",
        identity="System",
    )
    assert receipt.path.is_file()
    with zipfile.ZipFile(receipt.path) as archive:
        assert "SystemStructure.ssd" in archive.namelist()


def test_build_treats_context_architecture_as_already_selected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The graph owns selection; the builder forwards only its provenance."""
    _path, architecture = _load(tmp_path)
    system = architecture.get_part_def("System")
    node = _node(architecture, "System", BuildScope.COMPOSITE)
    context = BuildContext(
        architecture=architecture,
        composition=architecture.stored_key(system),
        output_dir=tmp_path / "out",
        publication_root=tmp_path / "published",
        selections={"source": "step"},
        configuration="StepSystem",
    )
    seen = {}

    def fake_generate(loaded, output_path, composition, **kwargs):
        seen.update(loaded=loaded, output_path=output_path, **kwargs)
        return output_path

    monkeypatch.setattr(
        "pyssp_sysml.builder.generate_ssp_from_architecture", fake_generate
    )

    SspBuilder().build(node, context)

    assert seen["loaded"] is architecture
    assert seen["resolve_selections"] is False
    assert seen["publication_root"] == tmp_path / "published"
    assert seen["selections"] == {"source": "step"}
    assert seen["configuration"] == "StepSystem"


def test_build_uses_metadata_roots_and_ignores_fmu_receipts(
    tmp_path: Path,
) -> None:
    model = fixture_text("generate-ssp/builder-metadata-roots.sysml")
    _path, architecture = _load(tmp_path, model)
    system = architecture.get_part_def("System")
    generated = architecture.get_part_def("Generated")
    node = _node(architecture, "System", BuildScope.COMPOSITE)
    output_dir = tmp_path / "out"
    fmu_root = tmp_path / "prebuilt"
    generated_fmu = _build_fmu(output_dir / "Generated.fmu", "generated")
    prebuilt_fmu = _build_fmu(
        fmu_root / "nested/Prebuilt.fmu", "include-only-prebuilt"
    )
    decoy = tmp_path / "Decoy.fmu"
    decoy.write_bytes(b"not an FMU")
    context = BuildContext(
        architecture=architecture,
        composition=architecture.stored_key(system),
        output_dir=output_dir,
        fmu_root=fmu_root,
        outputs={
            architecture.stored_key(generated): ArtifactReceipt(
                kind="fmu", path=decoy, identity="Generated"
            )
        },
    )

    receipt = SspBuilder().build(node, context)

    with zipfile.ZipFile(receipt.path) as archive:
        assert archive.read("resources/Generated.fmu") == generated_fmu.read_bytes()
        assert archive.read("resources/Prebuilt.fmu") == prebuilt_fmu.read_bytes()
        assert b"Decoy.fmu" not in archive.read("SystemStructure.ssd")


def test_registry_selects_ssp_for_composite_and_not_leaf(tmp_path: Path) -> None:
    _path, architecture = _load(tmp_path)
    registry = BuilderRegistry()
    builder = registry.register(SspBuilder())
    composite = _node(architecture, "System", BuildScope.COMPOSITE)
    leaf = _node(architecture, "Comp", BuildScope.LEAF)

    selected = registry.select(composite, architecture)
    assert selected is builder
    assert selected.id == "ssp"

    assert not builder.handles(leaf.part_def, architecture)
    with pytest.raises(BuilderSelectionError, match="no builder claims"):
        registry.select(leaf, architecture)
