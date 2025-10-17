"""Photogrammetry pipeline orchestration."""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

logger = logging.getLogger(__name__)


@dataclass
class ReconstructionConfig:
    """Configuration parameters for photogrammetric reconstruction."""

    images: list[Path]
    working_directory: Path
    output_directory: Path
    use_meshroom: bool = False
    meshroom_binary: str = "meshroom_batch"
    openmvg_sfm_bin: Path | None = None
    openmvs_bin: Path | None = None
    additional_args: list[str] | None = None


class ReconstructionService:
    """Run Structure-from-Motion and Multi-View Stereo toolchains."""

    def __init__(self, config: ReconstructionConfig) -> None:
        self.config = config

    def validate(self) -> None:
        if not self.config.images:
            raise ValueError("No input images supplied for reconstruction")
        for image in self.config.images:
            if not image.exists():
                raise FileNotFoundError(image)
        self.config.working_directory.mkdir(parents=True, exist_ok=True)
        self.config.output_directory.mkdir(parents=True, exist_ok=True)

    # Pipeline execution -------------------------------------------------------
    def run(self) -> Path:
        self.validate()
        if self.config.use_meshroom:
            return self._run_meshroom()
        return self._run_openmvg_openmvs()

    # Meshroom ----------------------------------------------------------------
    def _run_meshroom(self) -> Path:
        binary = self._resolve_cli_binary(self.config.meshroom_binary)

        project_file = self.config.working_directory / "meshroom_project.mg"
        cmd = [
            binary,
            "--input",
            str(self.config.images[0].parent),
            "--output",
            str(self.config.output_directory),
        ]
        if self.config.additional_args:
            cmd.extend(self.config.additional_args)

        logger.info("Running Meshroom: %s", " ".join(cmd))
        subprocess.run(cmd, check=True)
        return project_file

    # OpenMVG/OpenMVS ---------------------------------------------------------
    def _run_openmvg_openmvs(self) -> Path:
        if self.config.openmvg_sfm_bin is None or self.config.openmvs_bin is None:
            raise ValueError("OpenMVG/OpenMVS binaries must be configured")

        sfm_data = self.config.output_directory / "sfm_data.json"
        dense_mesh = self.config.output_directory / "scene_dense_mesh.ply"

        commands = list(self._build_openmvg_pipeline(sfm_data))
        commands.extend(self._build_openmvs_pipeline(sfm_data, dense_mesh))

        for cmd in commands:
            logger.info("Running: %s", " ".join(map(str, cmd)))
            subprocess.run(cmd, check=True)

        return dense_mesh

    def _build_openmvg_pipeline(self, sfm_data: Path) -> Iterable[list[str]]:
        binary = Path(self.config.openmvg_sfm_bin)
        matches_dir = self.config.working_directory / "matches"
        reconstruction_dir = self.config.working_directory / "reconstruction"
        matches_dir.mkdir(exist_ok=True, parents=True)
        reconstruction_dir.mkdir(exist_ok=True, parents=True)

        image_dir = str(self.config.images[0].parent)

        return [
            [
                self._tool_path(binary, "openMVG_main_SfMInit_ImageListing"),
                "-i",
                image_dir,
                "-o",
                str(matches_dir),
            ],
            [
                self._tool_path(binary, "openMVG_main_ComputeFeatures"),
                "-i",
                str(matches_dir / "sfm_data.json"),
                "-o",
                str(matches_dir),
            ],
            [
                self._tool_path(binary, "openMVG_main_ComputeMatches"),
                "-i",
                str(matches_dir / "sfm_data.json"),
                "-o",
                str(matches_dir),
            ],
            [
                self._tool_path(binary, "openMVG_main_IncrementalSfM"),
                "-i",
                str(matches_dir / "sfm_data.json"),
                "-m",
                str(matches_dir),
                "-o",
                str(reconstruction_dir),
            ],
            [
                self._tool_path(binary, "openMVG_main_ConvertSfM_DataFormat"),
                "-i",
                str(reconstruction_dir / "sfm_data.bin"),
                "-o",
                str(sfm_data),
                "-V",
            ],
        ]

    def _build_openmvs_pipeline(self, sfm_data: Path, output_mesh: Path) -> Iterable[list[str]]:
        binary = Path(self.config.openmvs_bin)
        intermediate = self.config.working_directory / "openmvs"
        intermediate.mkdir(exist_ok=True, parents=True)

        return [
            [
                self._tool_path(binary, "DensifyPointCloud"),
                str(sfm_data),
                "--working-folder",
                str(intermediate),
            ],
            [
                self._tool_path(binary, "ReconstructMesh"),
                str(intermediate / "scene_dense.mvs"),
                "--output-file",
                str(output_mesh),
            ],
        ]

    # Export ------------------------------------------------------------------
    def generate_report(self) -> Path:
        self.config.output_directory.mkdir(parents=True, exist_ok=True)
        report = self.config.output_directory / "reconstruction_report.json"
        payload = {
            "images": [str(p) for p in self.config.images],
            "working_directory": str(self.config.working_directory),
            "output_directory": str(self.config.output_directory),
            "use_meshroom": self.config.use_meshroom,
        }
        report.write_text(json.dumps(payload, indent=2))
        return report

    # Helpers -----------------------------------------------------------------
    def _is_windows(self) -> bool:
        return os.name == "nt"

    def _append_exe(self, value: str) -> str:
        if not self._is_windows():
            return value
        if value.lower().endswith(".exe"):
            return value
        path = Path(value)
        if path.suffix:
            return value
        return f"{value}.exe"

    def _tool_path(self, base: Path | str, name: str) -> str:
        candidate = Path(base) / name
        path_str = str(candidate)
        return self._append_exe(path_str)

    def _resolve_cli_binary(self, binary: str | Path) -> str:
        original = str(binary)
        candidates = [original]
        appended = self._append_exe(original)
        if appended != original:
            candidates.append(appended)

        for option in candidates:
            if shutil.which(option) is not None or Path(option).exists():
                return option

        raise FileNotFoundError(f"Meshroom binary '{binary}' not found in PATH")
