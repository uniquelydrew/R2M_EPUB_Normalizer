from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urldefrag

from lxml import etree

from reporting.models import FileSummary, Issue, NormalizationResult, Severity

OPF_NS = {"opf": "http://www.idpf.org/2007/opf"}
DC_NS = {"dc": "http://purl.org/dc/elements/1.1/"}


@dataclass(slots=True)
class ManifestItem:
    item_id: str
    href: str
    media_type: str
    properties: str = ""


@dataclass(slots=True)
class PackageInfo:
    opf_path: Path
    opf_dir: Path
    manifest: dict[str, ManifestItem]
    spine_ids: list[str]
    nav_id: str | None
    language: str | None = None

    def resolve_href(self, href: str) -> Path:
        raw, _fragment = urldefrag(href)
        return (self.opf_dir / unquote(raw)).resolve()

    def spine_content_items(self) -> list[ManifestItem]:
        return [self.manifest[item_id] for item_id in self.spine_ids if item_id in self.manifest]


def parse_opf(opf_path: Path, result: NormalizationResult) -> PackageInfo | None:
    try:
        tree = etree.parse(str(opf_path), etree.XMLParser(resolve_entities=False, recover=False))
    except etree.XMLSyntaxError as exc:
        result.add_issue(Issue("issue-opf-001", "OPF-001", Severity.FATAL, f"OPF package is not parseable XML: {exc}.", str(opf_path)))
        return None
    root = tree.getroot()
    language_nodes = root.xpath(".//dc:language", namespaces=DC_NS)
    language = language_nodes[0].text.strip() if language_nodes and language_nodes[0].text else None
    manifest: dict[str, ManifestItem] = {}
    for item in root.xpath(".//opf:manifest/opf:item", namespaces=OPF_NS):
        item_id = item.get("id")
        href = item.get("href")
        media_type = item.get("media-type")
        if not item_id or not href or not media_type:
            result.add_issue(Issue("issue-opf-002-incomplete-item", "OPF-002", Severity.WARNING, "Manifest item is missing id, href, or media-type.", str(opf_path), evidence=etree.tostring(item, encoding="unicode")[:300]))
            continue
        if item_id in manifest:
            result.add_issue(Issue(f"issue-opf-duplicate-{item_id}", "OPF-002", Severity.ERROR, f"Duplicate manifest id: {item_id}.", str(opf_path), review_required=True))
        manifest[item_id] = ManifestItem(item_id, href, media_type, item.get("properties", ""))

    spine_ids: list[str] = []
    for itemref in root.xpath(".//opf:spine/opf:itemref", namespaces=OPF_NS):
        item_id = itemref.get("idref")
        if not item_id:
            result.add_issue(Issue("issue-opf-003-empty-spine", "OPF-003", Severity.ERROR, "Spine itemref is missing idref.", str(opf_path)))
            continue
        spine_ids.append(item_id)
        if item_id not in manifest:
            result.add_issue(Issue(f"issue-opf-003-{item_id}", "OPF-003", Severity.ERROR, f"Spine references missing manifest item: {item_id}.", str(opf_path), review_required=True))

    nav_id = next((item.item_id for item in manifest.values() if "nav" in item.properties.split()), None)
    if nav_id is None:
        ncx = next((item.item_id for item in manifest.values() if item.media_type == "application/x-dtbncx+xml"), None)
        if ncx is None:
            result.add_issue(Issue("issue-opf-004-no-nav", "OPF-004", Severity.WARNING, "No EPUB navigation document or NCX manifest item found.", str(opf_path), review_required=True))

    opf_dir = opf_path.parent
    for item in manifest.values():
        resolved = (opf_dir / unquote(urldefrag(item.href)[0])).resolve()
        result.file_summaries.setdefault(str(resolved), FileSummary(str(resolved), item.media_type))
        if not resolved.exists():
            result.add_issue(Issue(f"issue-opf-002-missing-{item.item_id}", "OPF-002", Severity.ERROR, f"Manifest href does not resolve: {item.href}.", str(opf_path), evidence=item.item_id, review_required=True))

    result.statistics["manifest_items"] = len(manifest)
    result.statistics["spine_items"] = len(spine_ids)
    result.statistics["nav_present"] = nav_id is not None
    result.statistics["language"] = language
    return PackageInfo(opf_path, opf_dir, manifest, spine_ids, nav_id, language)
