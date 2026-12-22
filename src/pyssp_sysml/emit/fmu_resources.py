"""Resolve the FMU resources named by a projected composition."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from pyssp_sysml.projection.model import PartDef, SystemModel


@dataclass(frozen=True)
class _FmuResource:
    part_def: PartDef
    source: Path | None
    resource_name: str


def _ensure_contained(candidate: Path, root: Path, source: Path) -> None:
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ValueError(
            f"Relative FMU source '{source}' escapes FMU root '{root}'"
        ) from None


def _resolve_within_root(
    path: Path,
    root: Path,
    *,
    allow_external_symlinks: bool = False,
) -> Path:
    resolved_root = root.expanduser().resolve()
    lexical_candidate = Path(os.path.normpath(resolved_root / path))
    _ensure_contained(lexical_candidate, resolved_root, path)
    candidate = (resolved_root / path).resolve()
    if not allow_external_symlinks:
        _ensure_contained(candidate, resolved_root, path)
    return candidate


def _fmu_source_candidates(
    source: str,
    fmu_root: Path | None,
    source_fmu_root: Path | None = None,
) -> list[Path]:
    path = Path(source).expanduser()
    if path.is_absolute():
        return [path.resolve()]

    candidates = [_resolve_within_root(path, fmu_root or Path.cwd())]
    if source_fmu_root is not None:
        candidates.append(
            _resolve_within_root(
                path, source_fmu_root, allow_external_symlinks=True
            )
        )
    return list(dict.fromkeys(candidates))


def resolve_fmu_source(
    source: str,
    fmu_root: Path | None,
    source_fmu_root: Path | None = None,
) -> Path:
    candidates = _fmu_source_candidates(source, fmu_root, source_fmu_root)
    return next(
        (candidate for candidate in candidates if candidate.exists()),
        candidates[0],
    )


def _ensure_outside_publication_root(
    source: Path, part_name: str, publication_root: Path | None
) -> None:
    if publication_root is None:
        return
    resolved_source = source.resolve()
    resolved_root = publication_root.expanduser().resolve()
    if (
        resolved_source.is_relative_to(resolved_root)
        or resolved_root.is_relative_to(resolved_source)
    ):
        raise ValueError(
            f"FMU source for {part_name} overlaps publication root "
            f"'{resolved_root}': {resolved_source}"
        )


def collect_fmu_resources(
    model: SystemModel,
    fmu_root: Path | None,
    source_fmu_root: Path | None = None,
    *,
    publication_root: Path | None = None,
    allow_missing: bool = False,
) -> list[_FmuResource]:
    resources: list[_FmuResource] = []
    for part in model.components:
        resource_name = part.resource_name
        if not part.fmu_raw_source:
            # No FMU authored yet: the design structure leaves the component
            # unpopulated (empty SSD source).
            resources.append(_FmuResource(part, None, resource_name))
            continue

        candidates = _fmu_source_candidates(
            part.fmu_raw_source, fmu_root, source_fmu_root
        )
        source = next(
            (candidate for candidate in candidates if candidate.exists()), None
        )
        if source is None:
            if not allow_missing:
                if len(candidates) == 1:
                    detail = f": {candidates[0]}"
                else:
                    searched = ", ".join(str(path) for path in candidates)
                    detail = f"; searched: {searched}"
                raise FileNotFoundError(
                    f"FMU source for {part.name} does not exist{detail}"
                )
            resources.append(_FmuResource(part, None, resource_name))
            continue
        _ensure_outside_publication_root(source, part.name, publication_root)
        if source.is_file() and source.suffix.lower() != ".fmu":
            raise ValueError(
                f"FMU source for {part.name} must be a .fmu file or an "
                f"extracted FMU directory, got: {source}"
            )
        if source.is_dir() and not (source / "modelDescription.xml").is_file():
            raise FileNotFoundError(
                "FMU directory does not contain modelDescription.xml: "
                f"{source}"
            )

        resources.append(
            _FmuResource(
                part_def=part,
                source=source,
                resource_name=resource_name,
            )
        )
    return resources
