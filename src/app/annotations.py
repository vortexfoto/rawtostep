"""Shared annotation data structures for GUI and services."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Annotation:
    """Represents a user defined surface annotation."""

    name: str
    face_indices: list[int]
    notes: str = ""


@dataclass
class AnnotationModel:
    """Simple container tracking annotations for STEP export."""

    annotations: dict[str, Annotation] = field(default_factory=dict)

    def add_annotation(self, annotation: Annotation) -> None:
        logger.debug("Adding annotation %s", annotation.name)
        self.annotations[annotation.name] = annotation

    def remove_annotation(self, name: str) -> None:
        logger.debug("Removing annotation %s", name)
        self.annotations.pop(name, None)

    def serialize(self) -> dict[str, dict[str, object]]:
        return {
            name: {"faces": ann.face_indices, "notes": ann.notes}
            for name, ann in self.annotations.items()
        }

    def to_json(self) -> str:
        return json.dumps(self.serialize(), indent=2)
