"""
Parse and write FS25 save game data.

Key files inside a savegame folder:
  careerSavegame.xml  – map, difficulty, player name, active mods list
  farms.xml           – farm name, money, loan per farmId
  economy.xml         – field ownership
  vehicles.xml        – owned vehicles
"""
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from .xml_utils import get_attr, parse_xml, set_attr, write_xml


DIFFICULTY_LABELS = {
    "1": "Easy",
    "2": "Normal",
    "3": "Hard",
}

DIFFICULTY_VALUES = {v: k for k, v in DIFFICULTY_LABELS.items()}


@dataclass
class Farm:
    farm_id: str
    name: str
    money: float
    loan: float
    color: str
    _element: ET.Element | None = field(default=None, repr=False)

    def display_money(self) -> str:
        return f"${self.money:,.2f}"

    def display_loan(self) -> str:
        return f"${self.loan:,.2f}"


@dataclass
class SaveGame:
    path: Path
    # From careerSavegame.xml
    map_title: str = ""
    difficulty: str = ""
    player_name: str = ""
    grass_mowing: bool = True
    start_with_tutorial: bool = False
    active_mod_names: list[str] = field(default_factory=list)
    # From farms.xml
    farms: list[Farm] = field(default_factory=list)

    _career_tree: ET.ElementTree | None = field(default=None, repr=False)
    _farms_tree: ET.ElementTree | None = field(default=None, repr=False)

    # ------------------------------------------------------------------ load

    @classmethod
    def load(cls, save_dir: Path) -> "SaveGame":
        obj = cls(path=save_dir)
        obj._load_career()
        obj._load_farms()
        return obj

    def _load_career(self) -> None:
        tree = parse_xml(self.path / "careerSavegame.xml")
        self._career_tree = tree
        if tree is None:
            return
        root = tree.getroot()

        # <settings mapId="..." difficulty="..." playerName="..." ...>
        settings_elem = root.find(".//settings")
        if settings_elem is None:
            settings_elem = root  # some versions put attrs on root

        self.map_title = get_attr(settings_elem, "mapTitle") or get_attr(settings_elem, "mapId")
        self.difficulty = get_attr(settings_elem, "difficulty", "2")
        self.player_name = get_attr(settings_elem, "playerName")
        self.grass_mowing = get_attr(settings_elem, "grassMowing", "true").lower() == "true"

        # Active mods – FS25 stores them as <mod modName="..." ... /> elements
        for mod_elem in root.findall(".//mod"):
            mod_name = mod_elem.get("modName") or mod_elem.get("name", "")
            if mod_name:
                self.active_mod_names.append(mod_name)

        # Fallback: some versions store mods under <mods><mod .../>
        if not self.active_mod_names:
            for mod_elem in root.findall(".//mods/mod"):
                mod_name = mod_elem.get("modName") or mod_elem.get("name", "")
                if mod_name:
                    self.active_mod_names.append(mod_name)

    def _load_farms(self) -> None:
        tree = parse_xml(self.path / "farms.xml")
        self._farms_tree = tree
        if tree is None:
            return
        root = tree.getroot()
        for farm_elem in root.findall(".//farm"):
            try:
                money = float(farm_elem.get("money", "0"))
                loan = float(farm_elem.get("loan", "0"))
            except ValueError:
                money, loan = 0.0, 0.0
            farm = Farm(
                farm_id=farm_elem.get("farmId", "1"),
                name=farm_elem.get("name", "My Farm"),
                money=money,
                loan=loan,
                color=farm_elem.get("color", "1"),
                _element=farm_elem,
            )
            self.farms.append(farm)

    # ------------------------------------------------------------------ write

    def set_farm_money(self, farm_id: str, money: float) -> None:
        for farm in self.farms:
            if farm.farm_id == farm_id:
                farm.money = money
                if farm._element is not None:
                    farm._element.set("money", f"{money:.6f}")
                break

    def set_farm_loan(self, farm_id: str, loan: float) -> None:
        for farm in self.farms:
            if farm.farm_id == farm_id:
                farm.loan = loan
                if farm._element is not None:
                    farm._element.set("loan", f"{loan:.6f}")
                break

    def set_farm_name(self, farm_id: str, name: str) -> None:
        for farm in self.farms:
            if farm.farm_id == farm_id:
                farm.name = name
                if farm._element is not None:
                    farm._element.set("name", name)
                break

    def set_difficulty(self, difficulty: str) -> None:
        """difficulty: '1'=Easy, '2'=Normal, '3'=Hard"""
        self.difficulty = difficulty
        if self._career_tree is None:
            return
        root = self._career_tree.getroot()
        settings_elem = root.find(".//settings")
        if settings_elem is not None:
            set_attr(settings_elem, "difficulty", difficulty)
        else:
            root.set("difficulty", difficulty)

    def set_player_name(self, name: str) -> None:
        self.player_name = name
        if self._career_tree is None:
            return
        root = self._career_tree.getroot()
        settings_elem = root.find(".//settings")
        if settings_elem is not None:
            set_attr(settings_elem, "playerName", name)
        else:
            root.set("playerName", name)

    def set_grass_mowing(self, enabled: bool) -> None:
        self.grass_mowing = enabled
        if self._career_tree is None:
            return
        root = self._career_tree.getroot()
        settings_elem = root.find(".//settings")
        if settings_elem is not None:
            set_attr(settings_elem, "grassMowing", "true" if enabled else "false")

    def save_career(self) -> bool:
        if self._career_tree is None:
            return False
        write_xml(self._career_tree, self.path / "careerSavegame.xml")
        return True

    def save_farms(self) -> bool:
        if self._farms_tree is None:
            return False
        write_xml(self._farms_tree, self.path / "farms.xml")
        return True

    # ------------------------------------------------------------------ info

    @property
    def name(self) -> str:
        return self.path.name  # e.g. "savegame1"

    @property
    def slot(self) -> str:
        return self.name.replace("savegame", "Slot ")

    def difficulty_label(self) -> str:
        return DIFFICULTY_LABELS.get(self.difficulty, self.difficulty)

    def summary_farm(self) -> Farm | None:
        return self.farms[0] if self.farms else None

    def is_loaded(self) -> bool:
        return self._career_tree is not None or self._farms_tree is not None
