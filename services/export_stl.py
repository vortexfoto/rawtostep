"""Mesh export to STL utility functions."""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import trimesh  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    trimesh = None  # type: ignore


def export_to_stl(mesh_path: Path, output_path: Path, binary: bool = True) -> Path:
    """Export a mesh to STL using :mod:`trimesh`.

    Parameters
    ----------
    mesh_path:
        Input mesh file supported by ``trimesh``.
    output_path:
        Destination STL file path.
    binary:
        When ``True`` exports a binary STL, otherwise an ASCII STL.
    """
    if trimesh is None:
        raise ModuleNotFoundError("trimesh is required for STL export")

    logger.info("Exporting %s to STL -> %s", mesh_path, output_path)
    mesh = trimesh.load_mesh(mesh_path)
    mesh.export(output_path, file_type="stl" if binary else "stl_ascii")
    return output_path
