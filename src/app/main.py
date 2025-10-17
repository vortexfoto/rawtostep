"""Entry point for the desktop application."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError:  # pragma: no cover - optional dependency in CI
    QApplication = None  # type: ignore

from .gui import MainWindow

logger = logging.getLogger(__name__)


def run(argv: list[str] | None = None) -> int:
    """Run the Qt application.

    Parameters
    ----------
    argv:
        Optional list of CLI arguments. When ``None`` the arguments passed to the
        interpreter are used.

    Returns
    -------
    int
        Exit code of the application.
    """
    argv = list(sys.argv if argv is None else argv)
    logging.basicConfig(level=logging.INFO)

    if QApplication is None:
        logger.error(
            "PyQt6 is not installed. The GUI cannot start without the Qt runtime."
        )
        return 1

    app = QApplication(argv)
    window = MainWindow()
    window.show()

    if len(argv) > 1:
        for path in argv[1:]:
            file_path = Path(path)
            if file_path.exists():
                window.file_importer.load_file(file_path)

    return app.exec()


if __name__ == "__main__":  # pragma: no cover - manual invocation only
    sys.exit(run())
