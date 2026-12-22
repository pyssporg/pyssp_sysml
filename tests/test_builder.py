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


def _load(tmp_path: Path) -> tuple[Path, Architecture]:
    model_path = tmp_path / "model.sysml"
    write_model(model_path, MODEL)
    architecture = load(model_path, core_definitions())
    return model_path, architecture


def _node(architecture: Architecture, name: str, scope: BuildScope) -> BuildNode:
    part = architecture.get_part_def(name)
    return BuildNode(
        key=architecture.stored_key(part),
        part_def=part,
        scope=scope,
    )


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


def test_build_ignores_decoy_context_outputs(tmp_path: Path) -> None:
    _path, architecture = _load(tmp_path)
    system = architecture.get_part_def("System")
    comp = architecture.get_part_def("Comp")
    node = _node(architecture, "System", BuildScope.COMPOSITE)
    decoy = tmp_path / "Decoy.fmu"
    decoy.write_bytes(b"not an FMU")
    context = BuildContext(
        architecture=architecture,
        composition=architecture.stored_key(system),
        output_dir=tmp_path / "out",
        outputs={
            architecture.stored_key(comp): ArtifactReceipt(
                kind="fmu", path=decoy, identity="Comp"
            )
        },
    )

    with pytest.warns(UserWarning, match="FMU source is missing"):
        receipt = SspBuilder().build(node, context)

    with zipfile.ZipFile(receipt.path) as archive:
        assert archive.namelist() == ["SystemStructure.ssd"]
        ssd = archive.read("SystemStructure.ssd").decode(encoding="utf-8")
        assert 'name="comp" source=""' in ssd
        assert "Decoy.fmu" not in ssd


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
