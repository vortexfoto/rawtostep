"""Qt GUI components used by the desktop application."""
from __future__ import annotations

import json
import logging
from pathlib import Path

try:
    from PyQt6 import QtCore, QtGui
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (
        QFileDialog,
        QHBoxLayout,
        QInputDialog,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QSplitter,
        QTextEdit,
        QToolBar,
        QVBoxLayout,
        QWidget,
    )
    from PyQt6.Qt3DCore import Qt3DCore
    from PyQt6.Qt3DExtras import Qt3DExtras
except ModuleNotFoundError:  # pragma: no cover - optional dependency in CI
    QtCore = QtGui = Qt = QFileDialog = QHBoxLayout = QInputDialog = QLabel = None  # type: ignore
    QListWidget = QListWidgetItem = QMainWindow = QMessageBox = QPushButton = None  # type: ignore
    QSplitter = QTextEdit = QToolBar = QVBoxLayout = QWidget = None  # type: ignore
    Qt3DCore = Qt3DExtras = None  # type: ignore

from .annotations import Annotation, AnnotationModel
from .metadata import MetadataExtractor, MetadataSummary
from .viewer import Viewer3DController

logger = logging.getLogger(__name__)


class FileImporter(QtCore.QObject if QtCore else object):  # type: ignore[misc]
    """Handle opening image sequences and passing metadata to the UI."""

    file_loaded = QtCore.pyqtSignal(Path, MetadataSummary) if QtCore else None  # type: ignore[attr-defined]

    SUPPORTED_EXTENSIONS = {".nef", ".tiff", ".tif", ".jpg", ".jpeg"}

    def __init__(self, metadata_extractor: MetadataExtractor) -> None:
        super().__init__()  # type: ignore[misc]
        self._metadata_extractor = metadata_extractor

    def open_dialog(self, parent: QWidget | None = None) -> None:
        if QFileDialog is None:
            return
        paths, _ = QFileDialog.getOpenFileNames(
            parent,
            "Select input photographs",
            "",
            "Images (*.nef *.NEF *.tiff *.tif *.jpg *.jpeg)",
        )
        for path in map(Path, paths):
            self.load_file(path)

    def load_file(self, file_path: Path) -> None:
        if not file_path.exists():
            logger.warning("File %s does not exist", file_path)
            return

        if file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            logger.warning("Unsupported file type: %s", file_path.suffix)
            return

        metadata = self._metadata_extractor.extract(file_path)
        if self.file_loaded is not None:
            self.file_loaded.emit(file_path, metadata)  # type: ignore[union-attr]


class MetadataPanel(QWidget if QWidget else object):
    """Display metadata as JSON for quick inspection."""

    def __init__(self) -> None:
        if QWidget is None:  # pragma: no cover - GUI unavailable
            return
        super().__init__()
        layout = QVBoxLayout(self)
        self._text = QTextEdit()
        self._text.setReadOnly(True)
        layout.addWidget(self._text)

    def display(self, metadata: MetadataSummary) -> None:
        if QWidget is None:  # pragma: no cover - GUI unavailable
            return
        pretty = json.dumps(metadata.to_dict(), indent=2, sort_keys=True)
        self._text.setPlainText(pretty)


class AnnotationPanel(QWidget if QWidget else object):
    """Allows users to tag portions of the mesh for STEP export."""

    def __init__(self, annotations: AnnotationModel) -> None:
        if QWidget is None:  # pragma: no cover
            return
        super().__init__()
        self._annotations = annotations

        layout = QVBoxLayout(self)
        self._list = QListWidget()
        layout.addWidget(QLabel("Surface Annotations"))
        layout.addWidget(self._list)

        controls = QHBoxLayout()
        add_btn = QPushButton("Add")
        remove_btn = QPushButton("Remove")
        add_btn.clicked.connect(self._add_annotation)  # type: ignore[attr-defined]
        remove_btn.clicked.connect(self._remove_annotation)  # type: ignore[attr-defined]
        controls.addWidget(add_btn)
        controls.addWidget(remove_btn)
        layout.addLayout(controls)

    def _add_annotation(self) -> None:
        if QWidget is None:  # pragma: no cover
            return
        name, ok = QInputDialog.getText(self, "Annotation Name", "Name:")  # type: ignore[attr-defined]
        if not ok or not name:
            return
        annotation = Annotation(name=name, face_indices=[], notes="")
        self._annotations.add_annotation(annotation)
        self._refresh()

    def _remove_annotation(self) -> None:
        if QWidget is None:  # pragma: no cover
            return
        item = self._list.currentItem()
        if not item:
            return
        self._annotations.remove_annotation(item.text())
        self._refresh()

    def _refresh(self) -> None:
        if QWidget is None:  # pragma: no cover
            return
        self._list.clear()
        for name in sorted(self._annotations.annotations):
            QListWidgetItem(name, self._list)


class Viewer3D(QWidget if QWidget else object):
    """Embed a Qt3D view for mesh inspection."""

    def __init__(self, controller: Viewer3DController) -> None:
        if QWidget is None:  # pragma: no cover
            return
        super().__init__()
        self._controller = controller

        layout = QVBoxLayout(self)
        self._scene_view = Qt3DExtras.Qt3DWindow()
        container = QWidget.createWindowContainer(self._scene_view)
        layout.addWidget(container)

        self._root_entity = Qt3DCore.QEntity()
        self._scene_view.setRootEntity(self._root_entity)
        self._controller.initialize_scene(self._scene_view, self._root_entity)


class MainWindow(QMainWindow if QMainWindow else object):
    """Main application window embedding all tools."""

    def __init__(self) -> None:
        if QMainWindow is None:  # pragma: no cover - GUI unavailable
            return
        super().__init__()
        self.setWindowTitle("RawToSTEP")
        self.resize(1600, 900)

        self.metadata_panel = MetadataPanel()
        self.annotation_model = AnnotationModel()
        self.annotation_panel = AnnotationPanel(self.annotation_model)
        self.viewer_controller = Viewer3DController(self.annotation_model)
        self.viewer = Viewer3D(self.viewer_controller)

        self.file_importer = FileImporter(MetadataExtractor())
        if self.file_importer.file_loaded is not None:
            self.file_importer.file_loaded.connect(self._on_file_loaded)  # type: ignore[attr-defined]

        splitter = QSplitter()
        splitter.setOrientation(Qt.Horizontal)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        self._file_list = QListWidget()
        left_layout.addWidget(QLabel("Project Files"))
        left_layout.addWidget(self._file_list)
        left_layout.addWidget(self.metadata_panel)
        left_layout.addWidget(self.annotation_panel)

        splitter.addWidget(left_widget)
        splitter.addWidget(self.viewer)
        self.setCentralWidget(splitter)

        toolbar = QToolBar("Main")
        open_action = QtGui.QAction("Open", self)
        open_action.triggered.connect(lambda: self.file_importer.open_dialog(self))  # type: ignore[attr-defined]
        toolbar.addAction(open_action)

        export_annotations = QtGui.QAction("Export Annotations", self)
        export_annotations.triggered.connect(self._export_annotations)  # type: ignore[attr-defined]
        toolbar.addAction(export_annotations)

        self.addToolBar(toolbar)

    # Slots -----------------------------------------------------------------
    def _on_file_loaded(self, path: Path, metadata: MetadataSummary) -> None:
        QListWidgetItem(str(path), self._file_list)
        self.metadata_panel.display(metadata)
        self.viewer_controller.load_image_metadata(path, metadata)

    def _export_annotations(self) -> None:
        if QFileDialog is None:  # pragma: no cover
            return
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export annotations",
            "annotations.json",
            "JSON (*.json)",
        )
        if not save_path:
            return
        Path(save_path).write_text(self.annotation_model.to_json())
        QMessageBox.information(self, "Export", "Annotations exported successfully")
