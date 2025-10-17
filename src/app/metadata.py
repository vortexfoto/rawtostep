"""Metadata extraction utilities for supported image formats."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:  # Optional dependencies for metadata extraction.
    import rawpy  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional
    rawpy = None  # type: ignore

try:
    from PIL import Image, ExifTags  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional
    Image = None  # type: ignore
    ExifTags = None  # type: ignore

logger = logging.getLogger(__name__)


@dataclass
class MetadataSummary:
    """Lightweight representation of key metadata attributes."""

    width: int | None = None
    height: int | None = None
    camera_make: str | None = None
    camera_model: str | None = None
    iso: int | None = None
    exposure: str | None = None
    aperture: str | None = None
    focal_length: float | None = None
    extra: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "camera_make": self.camera_make,
            "camera_model": self.camera_model,
            "iso": self.iso,
            "exposure": self.exposure,
            "aperture": self.aperture,
            "focal_length": self.focal_length,
            "extra": self.extra or {},
        }


class MetadataExtractor:
    """Extract metadata using Pillow for TIFF/JPEG and rawpy for NEF files."""

    def extract(self, path: Path) -> MetadataSummary:
        suffix = path.suffix.lower()
        if suffix == ".nef" and rawpy is not None:
            return self._extract_nef(path)
        if Image is not None and suffix in {".tiff", ".tif", ".jpg", ".jpeg"}:
            return self._extract_pillow(path)
        logger.warning("Metadata extraction not supported for %s", suffix)
        return MetadataSummary(extra={"warning": "Unsupported format"})

    def _extract_nef(self, path: Path) -> MetadataSummary:
        if rawpy is None:  # pragma: no cover - optional
            return MetadataSummary(extra={"warning": "rawpy not available"})
        with rawpy.imread(str(path)) as raw:  # pragma: no cover - requires rawpy
            metadata = raw.metadata
            return MetadataSummary(
                width=metadata.width,
                height=metadata.height,
                camera_make=metadata.make,
                camera_model=metadata.model,
                iso=metadata.iso,
                exposure=str(metadata.shutter),
                aperture=str(metadata.aperture),
                focal_length=metadata.focal_length,
            )

    def _extract_pillow(self, path: Path) -> MetadataSummary:
        if Image is None:  # pragma: no cover - optional
            return MetadataSummary(extra={"warning": "Pillow not available"})
        with Image.open(path) as img:
            exif_data = img.getexif() if hasattr(img, "getexif") else {}
            width, height = img.size

        if exif_data:
            mapped = {ExifTags.TAGS.get(tag, str(tag)): value for tag, value in exif_data.items()}  # type: ignore[arg-type]
        else:
            mapped = {}

        return MetadataSummary(
            width=width,
            height=height,
            camera_make=mapped.get("Make"),
            camera_model=mapped.get("Model"),
            iso=mapped.get("ISOSpeedRatings"),
            exposure=mapped.get("ExposureTime"),
            aperture=mapped.get("FNumber"),
            focal_length=_parse_focal_length(mapped.get("FocalLength")),
            extra=mapped,
        )


def _parse_focal_length(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, tuple) and len(value) == 2:
        numerator, denominator = value
        if denominator:
            return float(numerator) / float(denominator)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
