"""3D viewer controller used by the Qt front-end."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

try:
    from PyQt6 import QtGui
    from PyQt6.Qt3DExtras import Qt3DExtras
except ModuleNotFoundError:  # pragma: no cover - optional dependency in CI
    QtGui = Qt3DExtras = None  # type: ignore

if TYPE_CHECKING:  # pragma: no cover
    from .annotations import AnnotationModel
    from .metadata import MetadataSummary

logger = logging.getLogger(__name__)


@dataclass
class Measurement:
    """Simple representation of a measurement between two points."""

    start: tuple[float, float, float]
    end: tuple[float, float, float]

    @property
    def distance(self) -> float:
        from math import sqrt

        sx, sy, sz = self.start
        ex, ey, ez = self.end
        return sqrt((sx - ex) ** 2 + (sy - ey) ** 2 + (sz - ez) ** 2)


class Viewer3DController:
    """Encapsulates viewer logic to support testing without the GUI runtime."""

    def __init__(self, annotations: "AnnotationModel") -> None:
        self._annotations = annotations
        self._measurements: list[Measurement] = []
        self._scene_root = None

    # Rendering ----------------------------------------------------------------
    def initialize_scene(self, window, root_entity) -> None:  # pragma: no cover - Qt only
        if Qt3DExtras is None:
            return
        camera = window.camera()
        camera.lens().setPerspectiveProjection(45.0, 16 / 9, 0.1, 1000)
        camera.setPosition(QtGui.QVector3D(0, 0, 10))
        camera.setViewCenter(QtGui.QVector3D(0, 0, 0))

        manipulator = Qt3DExtras.QOrbitCameraController(root_entity)
        manipulator.setCamera(camera)

    # Data ---------------------------------------------------------------------
    def load_mesh(self, mesh_path: Path) -> None:
        logger.info("Loading mesh into viewer: %s", mesh_path)
        self._current_mesh = mesh_path

    def load_image_metadata(self, image_path: Path, metadata: "MetadataSummary") -> None:
        logger.info("Metadata received for viewer overlay: %s", image_path)
        self._last_metadata = metadata

    # Measurements --------------------------------------------------------------
    def add_measurement(self, measurement: Measurement) -> None:
        self._measurements.append(measurement)

    def list_measurements(self) -> list[Measurement]:
        return list(self._measurements)

    def clear_measurements(self) -> None:
        self._measurements.clear()
