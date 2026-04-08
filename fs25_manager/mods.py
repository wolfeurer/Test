"""
Mod management for FS25.

FS25 mods are .zip files (or folders) placed in the mods directory.
The game reads a modDesc.xml inside each zip/folder to get metadata.

This module:
  - Scans the mods directory and reads basic mod metadata
  - Cross-references which mods are active in a given save game
  - Enables / disables mods by moving them to/from a "disabled_mods" folder
"""
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Mod:
    filename: str        # e.g. "FS25_SomeMod.zip" or "FS25_SomeMod" (folder)
    name: str            # internal mod name (modName in careerSavegame)
    title: str           # human-readable title from modDesc.xml
    author: str
    version: str
    description: str
    is_zip: bool
    path: Path
    enabled: bool = True  # False if in disabled_mods subfolder

    @property
    def display_name(self) -> str:
        return self.title if self.title else self.name


def _read_moddesc_from_zip(zip_path: Path) -> dict:
    """Extract metadata from modDesc.xml inside a mod zip."""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            if "modDesc.xml" not in zf.namelist():
                return {}
            with zf.open("modDesc.xml") as f:
                tree = ET.parse(f)
                return _parse_moddesc(tree.getroot())
    except (zipfile.BadZipFile, ET.ParseError, KeyError):
        return {}


def _read_moddesc_from_folder(folder_path: Path) -> dict:
    """Read modDesc.xml from an unzipped mod folder."""
    moddesc = folder_path / "modDesc.xml"
    if not moddesc.exists():
        return {}
    try:
        tree = ET.parse(str(moddesc))
        return _parse_moddesc(tree.getroot())
    except ET.ParseError:
        return {}


def _parse_moddesc(root: ET.Element) -> dict:
    """Extract title, author, version, description from modDesc root element."""
    data: dict = {}

    title_elem = root.find(".//title/en")
    if title_elem is None:
        title_elem = root.find(".//title")
        if title_elem is not None and len(title_elem):
            title_elem = list(title_elem)[0]  # first language
    data["title"] = title_elem.text.strip() if title_elem is not None and title_elem.text else ""

    desc_elem = root.find(".//description/en")
    if desc_elem is None:
        desc_elem = root.find(".//description")
        if desc_elem is not None and len(desc_elem):
            desc_elem = list(desc_elem)[0]
    data["description"] = desc_elem.text.strip() if desc_elem is not None and desc_elem.text else ""

    author_elem = root.find(".//author")
    data["author"] = author_elem.text.strip() if author_elem is not None and author_elem.text else ""

    version_elem = root.find(".//version")
    data["version"] = version_elem.text.strip() if version_elem is not None and version_elem.text else ""

    return data


def _stem_to_mod_name(filename: str) -> str:
    """Convert filename stem to mod name (strip .zip, keep folder name)."""
    return Path(filename).stem


def scan_mods_dir(mods_dir: Path) -> list[Mod]:
    """
    Scan *mods_dir* for installed mods (.zip files or subdirectories with modDesc.xml).
    Also checks *mods_dir/disabled_mods* for disabled mods.
    """
    if not mods_dir.exists():
        return []

    mods: list[Mod] = []

    def _collect(directory: Path, enabled: bool) -> None:
        for entry in sorted(directory.iterdir()):
            if entry.is_file() and entry.suffix.lower() == ".zip":
                meta = _read_moddesc_from_zip(entry)
                mod_name = _stem_to_mod_name(entry.name)
                mods.append(Mod(
                    filename=entry.name,
                    name=mod_name,
                    title=meta.get("title", ""),
                    author=meta.get("author", ""),
                    version=meta.get("version", ""),
                    description=meta.get("description", ""),
                    is_zip=True,
                    path=entry,
                    enabled=enabled,
                ))
            elif entry.is_dir() and entry.name != "disabled_mods":
                moddesc = entry / "modDesc.xml"
                if moddesc.exists():
                    meta = _read_moddesc_from_folder(entry)
                    mods.append(Mod(
                        filename=entry.name,
                        name=entry.name,
                        title=meta.get("title", ""),
                        author=meta.get("author", ""),
                        version=meta.get("version", ""),
                        description=meta.get("description", ""),
                        is_zip=False,
                        path=entry,
                        enabled=enabled,
                    ))

    _collect(mods_dir, enabled=True)

    disabled_dir = mods_dir / "disabled_mods"
    if disabled_dir.exists():
        _collect(disabled_dir, enabled=False)

    return mods


def disable_mod(mod: Mod, mods_dir: Path) -> bool:
    """Move a mod to the disabled_mods subfolder. Returns True on success."""
    disabled_dir = mods_dir / "disabled_mods"
    disabled_dir.mkdir(exist_ok=True)
    dest = disabled_dir / mod.filename
    try:
        mod.path.rename(dest)
        mod.path = dest
        mod.enabled = False
        return True
    except OSError:
        return False


def enable_mod(mod: Mod, mods_dir: Path) -> bool:
    """Move a mod from disabled_mods back to the mods directory. Returns True on success."""
    dest = mods_dir / mod.filename
    try:
        mod.path.rename(dest)
        mod.path = dest
        mod.enabled = True
        return True
    except OSError:
        return False


def get_save_active_mods(active_mod_names: list[str], all_mods: list[Mod]) -> list[Mod]:
    """Return mods from *all_mods* that are listed as active in a save game."""
    name_set = set(active_mod_names)
    return [m for m in all_mods if m.name in name_set]
