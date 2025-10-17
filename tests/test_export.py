from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import services.export_stl as export_stl
import services.export_step as export_step


def test_export_stl_calls_trimesh(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mesh_path = tmp_path / "mesh.ply"
    mesh_path.write_text("ply")
    output_path = tmp_path / "mesh.stl"

    class FakeMesh:
        def export(self, path, file_type="stl"):
            Path(path).write_text(f"exported:{file_type}")

    def fake_load(path):
        return FakeMesh()

    monkeypatch.setattr(export_stl, "trimesh", SimpleNamespace(load_mesh=fake_load))

    export_stl.export_to_stl(mesh_path, output_path)
    assert output_path.read_text().startswith("exported")


def test_step_exporter_requires_dependencies(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    exporter = export_step.StepExporter()
    mesh_path = tmp_path / "mesh.ply"
    mesh_path.write_text("ply")
    output_path = tmp_path / "mesh.stp"

    monkeypatch.setattr(export_step, "trimesh", None)
    monkeypatch.setattr(export_step, "np", None)

    with pytest.raises(ModuleNotFoundError):
        exporter.export(mesh_path, output_path)
