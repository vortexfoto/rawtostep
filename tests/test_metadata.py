from __future__ import annotations

from pathlib import Path

import pytest

from src.app.metadata import MetadataExtractor


@pytest.mark.skipif(pytest.importorskip("PIL", reason="Pillow is required for this test") is None, reason="Pillow missing")
def test_metadata_extraction_jpeg(tmp_path: Path) -> None:
    from PIL import Image

    image_path = tmp_path / "test.jpg"
    Image.new("RGB", (64, 32), color="red").save(image_path)

    extractor = MetadataExtractor()
    metadata = extractor.extract(image_path)

    assert metadata.width == 64
    assert metadata.height == 32
    assert metadata.extra is not None
