from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

import services.mesh_processing as mesh_processing


def test_clean_mesh_without_pymeshfix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "source.ply"
    target = tmp_path / "target.ply"
    source.write_bytes(b"ply data")

    monkeypatch.setattr(mesh_processing, "pymeshfix", None)

    result = mesh_processing.clean_mesh(source, target)
    assert result == target
    assert target.read_bytes() == b"ply data"


def test_run_meshlab_script(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    commands: list[list[str]] = []

    def fake_run(cmd, check):
        commands.append(cmd)
        return MagicMock()

    monkeypatch.setattr(mesh_processing.subprocess, "run", fake_run)

    mesh = tmp_path / "mesh.ply"
    script = tmp_path / "script.mlx"
    mesh.write_text("ply")
    script.write_text("ml")

    mesh_processing.run_meshlab_script(mesh, script)
    assert commands
    assert commands[0][0] == "meshlabserver"
