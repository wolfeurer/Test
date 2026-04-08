"""
Detect and resolve FS25 save game directory paths across platforms.
"""
import os
import sys
from pathlib import Path


def get_default_fs25_dir() -> Path | None:
    """Return the default FS25 documents directory for the current platform."""
    if sys.platform == "win32":
        docs = Path(os.environ.get("USERPROFILE", "~")).expanduser() / "Documents"
        return docs / "My Games" / "FarmingSimulator2025"
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "FarmingSimulator2025"
    else:
        # Linux – try both XDG_DATA_HOME and the common Steam path
        xdg = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        candidates = [
            xdg / "FarmingSimulator2025",
            Path.home() / ".steam" / "steam" / "userdata",
            Path.home() / "FarmingSimulator2025",
        ]
        for c in candidates:
            if c.exists():
                return c
        return None


def find_fs25_dir(override: str | None = None) -> Path | None:
    """
    Return the FS25 base directory.
    Uses *override* if given, otherwise auto-detects.
    Returns None if nothing is found.
    """
    if override:
        p = Path(override).expanduser()
        return p if p.exists() else None
    return get_default_fs25_dir()


def list_savegames(fs25_dir: Path) -> list[Path]:
    """Return sorted list of savegame folders inside *fs25_dir*."""
    saves = sorted(
        [d for d in fs25_dir.iterdir() if d.is_dir() and d.name.startswith("savegame")],
        key=lambda d: d.name,
    )
    return saves


def get_game_settings_path(fs25_dir: Path) -> Path:
    return fs25_dir / "gameSettings.xml"


def get_mods_dir(fs25_dir: Path, override_dir: str | None = None) -> Path:
    """Return the mods directory (custom override or default)."""
    if override_dir:
        return Path(override_dir)
    return fs25_dir / "mods"
