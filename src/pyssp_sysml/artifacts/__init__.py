"""SSP-family composition wrappers.

Each module owns one artifact: SSD, SSV, SSM, SSP, or the analysis descriptor.
Its path-based ``generate_*`` function loads, selects, and projects the SysML
architecture, then calls the parser-free emitter in :mod:`pyssp_sysml.emit`.
``generate_ssp_from_architecture`` starts from an already-loaded architecture.
The ``build_*`` seams accept projection records; ``build_ssd``'s legacy
``(ssd, part_def, architecture)`` form projects on the fly for callers that
already hold a loaded architecture.
"""
