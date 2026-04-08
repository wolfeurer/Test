"""
Read and write the global FS25 gameSettings.xml file.

Relevant elements:
  <gameSettings>
    <setting name="..." value="..." />       (many settings)
    <modsDirectoryOverride active="true/false" directory="..." />
    ...
  </gameSettings>
"""
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from .xml_utils import get_attr, parse_xml, set_attr, write_xml


# Settings we surface in the UI (display name, XML attribute key)
KNOWN_SETTINGS: list[tuple[str, str]] = [
    ("Language", "language"),
    ("Volume (Master)", "masterVolume"),
    ("Volume (Music)", "musicVolume"),
    ("Volume (SFX)", "sfxVolume"),
    ("Volume (Voice)", "voiceVolume"),
    ("Volume (Environment)", "environmentVolume"),
    ("Resolution (Width)", "screenWidth"),
    ("Resolution (Height)", "screenHeight"),
    ("Fullscreen", "fullscreen"),
    ("VSync", "vsync"),
    ("Shadow Quality", "shadowQuality"),
    ("SSAO Quality", "ssaoQuality"),
    ("Texture Filtering", "textureFilteringQuality"),
    ("Foliage Draw Distance", "foliageDrawDistance"),
    ("Terrain Quality", "terrainQuality"),
    ("LOD Distance", "lodDistanceCoeff"),
    ("View Distance", "viewDistanceCoeff"),
    ("Foliage View Distance", "foliageViewDistanceCoeff"),
    ("Framerate Limit", "maxFps"),
    ("Show FPS", "showFps"),
    ("Auto-Save Interval", "autoSaveInterval"),
    ("Use Steam Cloud", "useSteamCloud"),
]


@dataclass
class GameSettings:
    path: Path
    settings: dict[str, str] = field(default_factory=dict)
    mods_override_active: bool = False
    mods_override_dir: str = ""
    _tree: ET.ElementTree | None = field(default=None, repr=False)

    @classmethod
    def load(cls, path: Path) -> "GameSettings":
        tree = parse_xml(path)
        obj = cls(path=path, _tree=tree)
        if tree is None:
            return obj

        root = tree.getroot()

        # Read all <setting name="..." value="..."> elements
        for elem in root.findall(".//setting"):
            name = elem.get("name", "")
            value = elem.get("value", "")
            if name:
                obj.settings[name] = value

        # Also read direct child elements that use name/value attributes
        # (some FS versions use <setting name="x" value="y"/> at top level)
        for elem in root:
            if elem.tag != "setting":
                # Try to read as a setting by tag name
                if elem.text and elem.text.strip():
                    obj.settings[elem.tag] = elem.text.strip()
                elif elem.get("value") is not None:
                    obj.settings[elem.tag] = elem.get("value", "")

        # Mods directory override
        mods_elem = root.find(".//modsDirectoryOverride")
        if mods_elem is not None:
            obj.mods_override_active = get_attr(mods_elem, "active", "false").lower() == "true"
            obj.mods_override_dir = get_attr(mods_elem, "directory", "")

        return obj

    def get(self, key: str, default: str = "") -> str:
        return self.settings.get(key, default)

    def set(self, key: str, value: str) -> None:
        self.settings[key] = value
        if self._tree is None:
            return
        root = self._tree.getroot()
        # Try to find existing <setting name="key">
        for elem in root.findall(".//setting"):
            if elem.get("name") == key:
                set_attr(elem, "value", value)
                return
        # Try direct child element
        for elem in root:
            if elem.tag == key:
                if elem.get("value") is not None:
                    set_attr(elem, "value", value)
                else:
                    elem.text = value
                return
        # Create new setting element
        new_elem = ET.SubElement(root, "setting")
        new_elem.set("name", key)
        new_elem.set("value", value)

    def set_mods_override(self, active: bool, directory: str = "") -> None:
        self.mods_override_active = active
        self.mods_override_dir = directory
        if self._tree is None:
            return
        root = self._tree.getroot()
        mods_elem = root.find(".//modsDirectoryOverride")
        if mods_elem is None:
            mods_elem = ET.SubElement(root, "modsDirectoryOverride")
        set_attr(mods_elem, "active", "true" if active else "false")
        set_attr(mods_elem, "directory", directory)

    def save(self) -> bool:
        if self._tree is None:
            return False
        write_xml(self._tree, self.path)
        return True

    def is_loaded(self) -> bool:
        return self._tree is not None
