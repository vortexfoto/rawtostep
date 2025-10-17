from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from services.reconstruction import ReconstructionConfig, ReconstructionService


def test_reconstruction_builds_commands(tmp_path: Path) -> None:
    images = [tmp_path / "img1.jpg", tmp_path / "img2.jpg"]
    for image in images:
        image.write_bytes(b"fake")

    config = ReconstructionConfig(
        images=images,
        working_directory=tmp_path / "work",
        output_directory=tmp_path / "out",
        openmvg_sfm_bin=tmp_path / "bin/mvg",
        openmvs_bin=tmp_path / "bin/mvs",
    )

    service = ReconstructionService(config)

    with patch("services.reconstruction.subprocess.run") as run_mock:
        run_mock.side_effect = [MagicMock()] * 7
        service.run()

    assert run_mock.call_count == 7


def test_meshroom_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    image = tmp_path / "img.nef"
    image.write_bytes(b"fake")
    binary = tmp_path / "meshroom_batch"
    binary.write_text("#!/bin/sh")
    binary.chmod(0o755)

    config = ReconstructionConfig(
        images=[image],
        working_directory=tmp_path / "work",
        output_directory=tmp_path / "out",
        use_meshroom=True,
        meshroom_binary=str(binary),
    )

    service = ReconstructionService(config)

    calls: list[list[str]] = []

    def fake_run(cmd, check):
        calls.append(cmd)
        return MagicMock()

    monkeypatch.setattr("services.reconstruction.subprocess.run", fake_run)
    monkeypatch.setattr("services.reconstruction.shutil.which", lambda _: str(binary))

    service.run()
    assert any("--output" in arg for cmd in calls for arg in cmd)


def test_generate_report(tmp_path: Path) -> None:
    image = tmp_path / "img.jpg"
    image.write_bytes(b"fake")
    config = ReconstructionConfig(
        images=[image],
        working_directory=tmp_path / "work",
        output_directory=tmp_path / "out",
        openmvg_sfm_bin=tmp_path,
        openmvs_bin=tmp_path,
    )
    service = ReconstructionService(config)
    report = service.generate_report()
    payload = json.loads(report.read_text())
    assert payload["images"]
    assert payload["output_directory"].endswith("out")


def test_windows_binary_resolution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    image = tmp_path / "img.jpg"
    image.write_bytes(b"fake")
    config = ReconstructionConfig(
        images=[image],
        working_directory=tmp_path / "work",
        output_directory=tmp_path / "out",
        openmvg_sfm_bin=tmp_path,
        openmvs_bin=tmp_path,
    )
    service = ReconstructionService(config)
    service._is_windows = lambda: True  # type: ignore[assignment]

    exe_path = service._tool_path(tmp_path, "openMVG_main_SfMInit_ImageListing")
    assert exe_path.endswith(".exe")

    meshroom_stub = tmp_path / "meshroom_batch"
    meshroom_stub.with_suffix(".exe").write_text("echo")
    monkeypatch.setattr("services.reconstruction.shutil.which", lambda _: None)
    resolved = service._resolve_cli_binary(meshroom_stub)
    assert resolved.endswith(".exe")
