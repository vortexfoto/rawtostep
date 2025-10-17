"""Mesh processing utilities for cleaning and simplification."""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import pymeshfix  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional
    pymeshfix = None  # type: ignore

try:
    import trimesh  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional
    trimesh = None  # type: ignore


def clean_mesh(input_mesh: Path, output_mesh: Path) -> Path:
    """Repair manifold issues using PyMeshFix when available."""
    logger.info("Cleaning mesh: %s", input_mesh)
    if pymeshfix is None:
        logger.warning("PyMeshFix not available, copying input mesh")
        output_mesh.write_bytes(input_mesh.read_bytes())
        return output_mesh

    mesh = trimesh.load_mesh(input_mesh) if trimesh else None
    if mesh is None:
        raise RuntimeError("trimesh is required with PyMeshFix to load mesh data")

    fixer = pymeshfix.MeshFix(mesh.vertices, mesh.faces)
    fixer.repair(verbose=False)
    mesh_clean = trimesh.Trimesh(fixer.v, fixer.f)
    mesh_clean.export(output_mesh)
    return output_mesh


def simplify_mesh(input_mesh: Path, output_mesh: Path, target_faces: int) -> Path:
    """Simplify the mesh using trimesh's simplification wrappers."""
    logger.info("Simplifying mesh: %s -> target faces=%s", input_mesh, target_faces)
    if trimesh is None:
        raise ModuleNotFoundError("trimesh is required for mesh simplification")

    mesh = trimesh.load_mesh(input_mesh)
    simplified = mesh.simplify_quadratic_decimation(target_faces)
    simplified.export(output_mesh)
    return output_mesh


def run_meshlab_script(mesh: Path, script: Path, output: Path | None = None) -> Path:
    """Execute a MeshLab server script for custom processing."""
    output = output or mesh
    command = ["meshlabserver", "-i", str(mesh), "-o", str(output), "-s", str(script)]
    logger.info("Running MeshLab script: %s", " ".join(command))
    subprocess.run(command, check=True)
    return output
