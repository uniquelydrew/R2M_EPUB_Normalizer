from __future__ import annotations

import shutil
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from reporting.models import Action, ActionRisk, Issue, NormalizationResult, Severity

CONTAINER_PATH = "META-INF/container.xml"
CONTAINER_NS = {"ocf": "urn:oasis:names:tc:opendocument:xmlns:container"}


class EpubWorkspace:
    def __init__(self, input_path: Path, keep_dir: Path | None = None) -> None:
        self.input_path = input_path
        self.keep_dir = keep_dir
        self._temp: TemporaryDirectory[str] | None = None
        self.root: Path | None = None

    def __enter__(self) -> "EpubWorkspace":
        if self.keep_dir:
            self.keep_dir.mkdir(parents=True, exist_ok=True)
            self.root = self.keep_dir
            if any(self.root.iterdir()):
                shutil.rmtree(self.root)
                self.root.mkdir(parents=True, exist_ok=True)
        else:
            self._temp = TemporaryDirectory(prefix="r2m_epub_")
            self.root = Path(self._temp.name)
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if self._temp:
            self._temp.cleanup()


def extract_epub(input_path: Path, workspace: Path, result: NormalizationResult) -> bool:
    try:
        with zipfile.ZipFile(input_path, "r") as archive:
            archive.testzip()
            archive.extractall(workspace)
    except (OSError, zipfile.BadZipFile) as exc:
        result.add_issue(Issue("issue-ocf-001", "OCF-001", Severity.FATAL, f"Unreadable EPUB ZIP: {exc}"))
        return False
    result.add_action(Action("action-ocf-extract", "OCF-001", "Extracted EPUB container for inspection.", risk=ActionRisk.LOSSLESS))
    return True


def resolve_package_path(workspace: Path, result: NormalizationResult) -> Path | None:
    container_file = workspace / CONTAINER_PATH
    if not container_file.exists():
        result.add_issue(Issue("issue-ocf-002", "OCF-002", Severity.FATAL, "Missing META-INF/container.xml.", CONTAINER_PATH))
        return None
    try:
        tree = ElementTree.parse(container_file)
    except ElementTree.ParseError as exc:
        result.add_issue(Issue("issue-ocf-002-parse", "OCF-002", Severity.FATAL, f"container.xml is not parseable: {exc}.", CONTAINER_PATH))
        return None
    rootfile = tree.find(".//ocf:rootfile", CONTAINER_NS)
    if rootfile is None or not rootfile.attrib.get("full-path"):
        result.add_issue(Issue("issue-ocf-002-rootfile", "OCF-002", Severity.FATAL, "container.xml does not declare an OPF rootfile.", CONTAINER_PATH))
        return None
    opf_rel = PurePosixPath(rootfile.attrib["full-path"])
    opf_path = workspace / Path(*opf_rel.parts)
    if not opf_path.exists():
        result.add_issue(Issue("issue-ocf-002-missing-opf", "OCF-002", Severity.FATAL, f"OPF package path does not exist: {opf_rel}.", CONTAINER_PATH))
        return None
    return opf_path


def write_epub(workspace: Path, output_path: Path, result: NormalizationResult) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    mimetype = workspace / "mimetype"
    with zipfile.ZipFile(output_path, "w") as archive:
        if mimetype.exists():
            archive.write(mimetype, "mimetype", compress_type=zipfile.ZIP_STORED)
        else:
            archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            result.add_issue(Issue("issue-ocf-003-mimetype", "OCF-003", Severity.WARNING, "Missing mimetype file was recreated.", "mimetype", auto_fixed=True))
        files = sorted(path for path in workspace.rglob("*") if path.is_file() and path.name != "mimetype")
        for path in files:
            arcname = path.relative_to(workspace).as_posix()
            archive.write(path, arcname, compress_type=zipfile.ZIP_DEFLATED)
    result.add_action(Action("action-ocf-package", "OCF-003", "Repackaged normalized EPUB with canonical ZIP ordering.", str(output_path), ActionRisk.LOSSLESS))
