"""Conversion of cleaned meshes to STEP using pythonocc-core."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, TYPE_CHECKING

logger = logging.getLogger(__name__)

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from src.app.annotations import AnnotationModel  # noqa: F401
else:  # pragma: no cover - runtime optional
    AnnotationModel = object  # type: ignore

try:
    from OCC.Core.BRepOffsetAPI import BRepOffsetAPI_MakeFilling
    from OCC.Core.GeomAbs import GeomAbs_C2
    from OCC.Core.gp import gp_Pnt
    from OCC.Core.STEPControl import STEPControl_Writer, STEPControl_AsIs
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    BRepOffsetAPI_MakeFilling = None  # type: ignore
    GeomAbs_C2 = None  # type: ignore
    gp_Pnt = None  # type: ignore
    STEPControl_Writer = STEPControl_AsIs = None  # type: ignore

try:
    import numpy as np
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    np = None  # type: ignore

try:
    import trimesh  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    trimesh = None  # type: ignore


@dataclass
class NurbsPatch:
    """Represents a subset of the mesh fitted with a NURBS surface."""

    face_indices: list[int]
    tolerance: float = 1e-3


class StepExporter:
    """Convert a triangle mesh into a STEP file with manual surface hints."""

    def __init__(self, annotations: AnnotationModel | None = None) -> None:
        self.annotations = annotations

    def export(self, mesh_path: Path, output_step: Path) -> Path:
        if trimesh is None or np is None:
            raise ModuleNotFoundError("trimesh and numpy are required for STEP export")
        if STEPControl_Writer is None:
            raise ModuleNotFoundError("pythonocc-core is required for STEP export")

        logger.info("Exporting STEP: %s -> %s", mesh_path, output_step)
        mesh = trimesh.load_mesh(mesh_path)
        patches = self._build_patches(mesh)
        compound = self._fit_nurbs(mesh, patches)

        writer = STEPControl_Writer()
        writer.Transfer(compound, STEPControl_AsIs)
        status = writer.Write(str(output_step))
        if status != 1:  # pragma: no cover - depends on OCC
            raise RuntimeError("Failed to write STEP file")
        return output_step

    # ------------------------------------------------------------------
    def _build_patches(self, mesh) -> list[NurbsPatch]:
        annotations = getattr(self.annotations, "annotations", None)
        if annotations:
            return [
                NurbsPatch(face_indices=annotation.face_indices or list(range(len(mesh.faces))))
                for annotation in annotations.values()
            ]
        return [NurbsPatch(face_indices=list(range(len(mesh.faces))))]

    def _fit_nurbs(self, mesh, patches: Iterable[NurbsPatch]):
        if BRepOffsetAPI_MakeFilling is None:
            raise ModuleNotFoundError("pythonocc-core is required for NURBS fitting")
        builder = BRepOffsetAPI_MakeFilling()
        builder.SetContinuity(GeomAbs_C2)

        vertices = mesh.vertices
        for patch in patches:
            for face_index in patch.face_indices:
                face_vertices = mesh.faces[face_index]
                pts = vertices[face_vertices]
                for point in pts:
                    occ_point = gp_Pnt(float(point[0]), float(point[1]), float(point[2]))
                    builder.Add(occ_point)

        builder.Build()
        shape = builder.Shape()
        return shape
