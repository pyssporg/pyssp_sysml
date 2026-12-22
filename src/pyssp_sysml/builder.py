"""Default SSP builder for the ``pycps_build`` builder contract.

``pycps_build`` owns the builder contract, registry, and planner.
``pyssp_sysml`` supplies the single default builder ``ssp``, wrapping
:func:`pyssp_sysml.artifacts.ssp.generate_ssp`. Assembly never calls a builder;
``pycps_build`` discovers this class through the ``pyssp.builders`` entry-point
group.
"""

from __future__ import annotations

from pycps_build.contract import ArtifactReceipt, BuildContext, BuildNode
from pycps_sysml.metadata.roles import SSP_MODEL_MARKER, is_ssp_model
from pycps_sysml.model import Architecture, PartDefinition

from pyssp_sysml.artifacts.ssp import generate_ssp


class SspBuilder:
    """Package one ``SspModel`` composition as an ``.ssp`` archive."""

    id = "ssp"

    def rank(
        self, part: PartDefinition, architecture: Architecture
    ) -> tuple[int, ...] | None:
        """Claim ``SspModel`` definitions, excluding the bare marker itself."""
        if part.name.rsplit("::", 1)[-1] == SSP_MODEL_MARKER:
            return None
        return (0,) if is_ssp_model(architecture, part) else None

    def handles(self, part: PartDefinition, architecture: Architecture) -> bool:
        """Claim ``SspModel`` definitions, excluding the bare marker itself."""
        return self.rank(part, architecture) is not None

    def build(self, node: BuildNode, context: BuildContext) -> ArtifactReceipt:
        """Generate ``<PartDefinition>.ssp`` from the on-disk FMUs."""
        if context.architecture_path is None:
            raise ValueError(
                "SspBuilder.build requires context.architecture_path; "
                "set it to the SysML architecture path"
            )
        output_path = context.output_dir / f"{node.part_def.name}.ssp"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        composition = context.architecture.stored_key(node.part_def)
        generate_ssp(
            context.architecture_path,
            output_path,
            composition,
            fmu_root=context.fmu_root,
            selections=dict(context.selections) or None,
            configuration=context.configuration,
            includes=context.includes or (),
        )
        return ArtifactReceipt(
            kind="ssp",
            path=output_path,
            identity=node.part_def.name,
        )
