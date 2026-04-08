"""
Thin helpers for reading and writing FS25 XML files.
All FS25 XML files use standard ElementTree-compatible XML.
"""
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_xml(path: Path) -> ET.ElementTree | None:
    """Parse an XML file, returning None if the file doesn't exist or is invalid."""
    if not path.exists():
        return None
    try:
        return ET.parse(str(path))
    except ET.ParseError:
        return None


def write_xml(tree: ET.ElementTree, path: Path) -> None:
    """Write an XML tree back to disk, creating a .bak backup first."""
    if path.exists():
        shutil.copy2(str(path), str(path) + ".bak")
    tree.write(str(path), encoding="utf-8", xml_declaration=True)


def get_attr(element: ET.Element | None, attr: str, default: str = "") -> str:
    if element is None:
        return default
    return element.get(attr, default)


def set_attr(element: ET.Element, attr: str, value: str) -> None:
    element.set(attr, value)
