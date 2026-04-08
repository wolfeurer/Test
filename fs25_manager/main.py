"""
FS25 Settings Manager – main interactive loop.
"""
import sys
from pathlib import Path

from . import ui
from .mods import Mod, disable_mod, enable_mod, get_save_active_mods, scan_mods_dir
from .paths import find_fs25_dir, get_game_settings_path, get_mods_dir, list_savegames
from .savegame import DIFFICULTY_LABELS, DIFFICULTY_VALUES, SaveGame
from .settings import KNOWN_SETTINGS, GameSettings


# ═══════════════════════════ save game sub-menus ════════════════════════════

def _edit_farm(save: SaveGame) -> None:
    if not save.farms:
        ui.warn("No farm data found in this save.")
        return

    ui.section("Farm Editor")
    ui.show_farms_table(save.farms)

    farm_choices = [(f.farm_id, f"Farm {f.farm_id}: {f.name}") for f in save.farms]
    farm_id = ui.menu(farm_choices, "Select farm to edit")
    if not farm_id:
        return

    farm = next((f for f in save.farms if f.farm_id == farm_id), None)
    if farm is None:
        return

    opts = [
        ("name", f"Change farm name  (current: {farm.name})"),
        ("money", f"Change money      (current: {farm.display_money()})"),
        ("loan", f"Change loan       (current: {farm.display_loan()})"),
    ]
    action = ui.menu(opts, f"Edit Farm {farm_id}")
    if not action:
        return

    if action == "name":
        new_name = ui.prompt("New farm name", default=farm.name)
        save.set_farm_name(farm_id, new_name)
        if save.save_farms():
            ui.success(f"Farm name updated to '{new_name}'.")
        else:
            ui.error("Could not save farms.xml – file not loaded.")

    elif action == "money":
        val = ui.prompt("New money amount (e.g. 100000)", default=str(int(farm.money)))
        try:
            save.set_farm_money(farm_id, float(val))
            if save.save_farms():
                ui.success(f"Money set to ${float(val):,.2f}.")
            else:
                ui.error("Could not save farms.xml.")
        except ValueError:
            ui.error("Invalid number.")

    elif action == "loan":
        val = ui.prompt("New loan amount (0 = no loan)", default=str(int(farm.loan)))
        try:
            save.set_farm_loan(farm_id, float(val))
            if save.save_farms():
                ui.success(f"Loan set to ${float(val):,.2f}.")
            else:
                ui.error("Could not save farms.xml.")
        except ValueError:
            ui.error("Invalid number.")


def _edit_career_settings(save: SaveGame) -> None:
    ui.section("Career Settings")
    ui.info(f"Player Name : {save.player_name or '(not set)'}")
    ui.info(f"Map         : {save.map_title or '(unknown)'}")
    ui.info(f"Difficulty  : {save.difficulty_label()}")
    ui.info(f"Grass Mowing: {'On' if save.grass_mowing else 'Off'}")

    opts = [
        ("player", f"Change player name  (current: {save.player_name})"),
        ("diff", f"Change difficulty   (current: {save.difficulty_label()})"),
        ("grass", f"Toggle grass mowing (current: {'On' if save.grass_mowing else 'Off'})"),
    ]
    action = ui.menu(opts, "Career Settings")
    if not action:
        return

    if action == "player":
        name = ui.prompt("New player name", default=save.player_name)
        save.set_player_name(name)
        if save.save_career():
            ui.success(f"Player name set to '{name}'.")

    elif action == "diff":
        diff_opts = [(v, f"{v} – {label}") for v, label in DIFFICULTY_LABELS.items()]
        choice = ui.menu(diff_opts, "Select difficulty")
        if choice:
            save.set_difficulty(choice)
            if save.save_career():
                ui.success(f"Difficulty set to {DIFFICULTY_LABELS[choice]}.")

    elif action == "grass":
        new_val = not save.grass_mowing
        save.set_grass_mowing(new_val)
        if save.save_career():
            ui.success(f"Grass mowing {'enabled' if new_val else 'disabled'}.")


def _view_save_mods(save: SaveGame, all_mods: list[Mod], mods_dir: Path) -> None:
    ui.section(f"Mods – {save.slot}")
    active_names = set(save.active_mod_names)

    if not all_mods and not active_names:
        ui.warn("No mods found in mods directory and no mods recorded in this save.")
        return

    if not all_mods:
        ui.info("Mods recorded in this save (mod files not found in mods directory):")
        for name in sorted(active_names):
            ui.console.print(f"  [cyan]{name}[/cyan]")
        return

    ui.show_mods_table(all_mods, active_names)

    opts = [
        ("enable", "Enable a disabled mod"),
        ("disable", "Disable an enabled mod"),
    ]
    action = ui.menu(opts, "Mod Actions")
    if not action:
        return

    if action == "disable":
        enabled = [m for m in all_mods if m.enabled]
        if not enabled:
            ui.warn("No enabled mods to disable.")
            return
        choices = [(str(i), f"{m.display_name} ({m.filename})") for i, m in enumerate(enabled, 1)]
        sel = ui.menu(choices, "Select mod to disable")
        if sel:
            mod = enabled[int(sel) - 1]
            if ui.confirm(f"Disable '{mod.display_name}'?"):
                if disable_mod(mod, mods_dir):
                    ui.success(f"'{mod.display_name}' moved to disabled_mods/")
                else:
                    ui.error("Failed to disable mod – check file permissions.")

    elif action == "enable":
        disabled = [m for m in all_mods if not m.enabled]
        if not disabled:
            ui.warn("No disabled mods to enable.")
            return
        choices = [(str(i), f"{m.display_name} ({m.filename})") for i, m in enumerate(disabled, 1)]
        sel = ui.menu(choices, "Select mod to enable")
        if sel:
            mod = disabled[int(sel) - 1]
            if ui.confirm(f"Enable '{mod.display_name}'?"):
                if enable_mod(mod, mods_dir):
                    ui.success(f"'{mod.display_name}' moved back to mods/")
                else:
                    ui.error("Failed to enable mod – check file permissions.")


def _savegame_menu(save_dir: Path, all_mods: list[Mod], mods_dir: Path) -> None:
    save = SaveGame.load(save_dir)

    while True:
        ui.header(
            f"FS25 Manager – {save.slot}",
            f"Map: {save.map_title or 'unknown'}  |  "
            f"Player: {save.player_name or 'unknown'}  |  "
            f"Difficulty: {save.difficulty_label()}"
        )

        farm = save.summary_farm()
        if farm:
            ui.info(f"Farm: {farm.name}  |  Money: {farm.display_money()}  |  Loan: {farm.display_loan()}")

        opts = [
            ("career", "Edit career settings (difficulty, player name, grass)"),
            ("farm", "Edit farm (name, money, loan)"),
            ("mods", f"Manage mods  ({len(save.active_mod_names)} recorded in save)"),
        ]
        action = ui.menu(opts, "Save Game Menu")
        if not action:
            return

        if action == "career":
            _edit_career_settings(save)
        elif action == "farm":
            _edit_farm(save)
        elif action == "mods":
            _view_save_mods(save, all_mods, mods_dir)


# ═══════════════════════════ game settings menu ═════════════════════════════

def _game_settings_menu(gs: GameSettings) -> None:
    while True:
        ui.header("FS25 Manager – Game Settings", str(gs.path))

        ui.section("Current Settings")
        ui.show_settings_table(gs.settings, KNOWN_SETTINGS)

        ui.section("Mods Directory")
        ui.info(f"Override active : {gs.mods_override_active}")
        ui.info(f"Override path   : {gs.mods_override_dir or '(default)'}")

        opts = [
            ("edit", "Edit a setting value"),
            ("mods_dir", "Configure mods directory override"),
        ]
        action = ui.menu(opts, "Game Settings Actions")
        if not action:
            return

        if action == "edit":
            # Show index-based selection from KNOWN_SETTINGS
            setting_opts = [(str(i), f"{name} (key: {key})") for i, (name, key) in enumerate(KNOWN_SETTINGS, 1)]
            sel = ui.menu(setting_opts, "Select setting to edit")
            if sel:
                idx = int(sel) - 1
                display_name, key = KNOWN_SETTINGS[idx]
                current = gs.get(key, "")
                new_val = ui.prompt(f"New value for '{display_name}'", default=current)
                gs.set(key, new_val)
                if gs.save():
                    ui.success(f"'{display_name}' set to '{new_val}'.")
                else:
                    ui.error("Could not save gameSettings.xml – file not loaded.")

        elif action == "mods_dir":
            ui.info(f"Current: active={gs.mods_override_active}, dir='{gs.mods_override_dir}'")
            active = ui.confirm("Enable mods directory override?", default=gs.mods_override_active)
            directory = ""
            if active:
                directory = ui.prompt("Mods directory path", default=gs.mods_override_dir)
            gs.set_mods_override(active, directory)
            if gs.save():
                ui.success("Mods directory override updated.")
            else:
                ui.error("Could not save gameSettings.xml – file not loaded.")


# ═══════════════════════════ global mods overview ═══════════════════════════

def _global_mods_menu(all_mods: list[Mod], mods_dir: Path) -> None:
    while True:
        ui.header("FS25 Manager – All Installed Mods", str(mods_dir))

        if not all_mods:
            ui.warn(f"No mods found in: {mods_dir}")
            ui.info("Make sure the path is correct and mods are installed as .zip files.")
            return

        ui.show_mods_table(all_mods)
        enabled_count = sum(1 for m in all_mods if m.enabled)
        disabled_count = len(all_mods) - enabled_count
        ui.info(f"Total: {len(all_mods)}  |  Enabled: {enabled_count}  |  Disabled: {disabled_count}")

        opts = [
            ("enable", "Enable a disabled mod"),
            ("disable", "Disable an enabled mod"),
            ("refresh", "Refresh mod list"),
        ]
        action = ui.menu(opts, "Mod Actions")
        if not action:
            return

        if action == "disable":
            enabled = [m for m in all_mods if m.enabled]
            if not enabled:
                ui.warn("No enabled mods.")
                continue
            choices = [(str(i), f"{m.display_name} ({m.filename})") for i, m in enumerate(enabled, 1)]
            sel = ui.menu(choices, "Select mod to disable")
            if sel:
                mod = enabled[int(sel) - 1]
                if ui.confirm(f"Disable '{mod.display_name}'?"):
                    if disable_mod(mod, mods_dir):
                        ui.success(f"'{mod.display_name}' disabled.")
                    else:
                        ui.error("Failed to disable mod.")

        elif action == "enable":
            disabled = [m for m in all_mods if not m.enabled]
            if not disabled:
                ui.warn("No disabled mods.")
                continue
            choices = [(str(i), f"{m.display_name} ({m.filename})") for i, m in enumerate(disabled, 1)]
            sel = ui.menu(choices, "Select mod to enable")
            if sel:
                mod = disabled[int(sel) - 1]
                if ui.confirm(f"Enable '{mod.display_name}'?"):
                    if enable_mod(mod, mods_dir):
                        ui.success(f"'{mod.display_name}' enabled.")
                    else:
                        ui.error("Failed to enable mod.")

        elif action == "refresh":
            all_mods[:] = scan_mods_dir(mods_dir)
            ui.success("Mod list refreshed.")


# ═══════════════════════════════ main entry ═════════════════════════════════

def run(fs25_dir_override: str | None = None) -> None:
    ui.console.clear()
    ui.header(
        "Farming Simulator 25 – Settings Manager",
        "Read and edit game settings, save games, and mods",
    )

    # ── locate FS25 directory ──
    fs25_dir = find_fs25_dir(fs25_dir_override)
    if fs25_dir is None:
        ui.warn("Could not auto-detect FS25 directory.")
        custom = ui.prompt("Enter path to your FS25 documents folder (or leave blank to exit)")
        if not custom:
            ui.error("No FS25 directory found. Exiting.")
            sys.exit(1)
        fs25_dir = Path(custom).expanduser()
        if not fs25_dir.exists():
            ui.error(f"Path does not exist: {fs25_dir}")
            sys.exit(1)

    ui.success(f"FS25 directory: {fs25_dir}")

    # ── load game settings ──
    gs_path = get_game_settings_path(fs25_dir)
    game_settings = GameSettings.load(gs_path)
    if not game_settings.is_loaded():
        ui.warn(f"gameSettings.xml not found at {gs_path} – game settings editing unavailable.")

    # ── determine mods directory ──
    mods_dir = get_mods_dir(
        fs25_dir,
        game_settings.mods_override_dir if game_settings.mods_override_active else None,
    )

    # ── scan mods ──
    all_mods = scan_mods_dir(mods_dir)
    ui.info(f"Mods directory : {mods_dir}  ({len(all_mods)} mods found)")

    # ── list save games ──
    save_dirs = list_savegames(fs25_dir)
    ui.info(f"Save games found: {len(save_dirs)}")

    # ── main menu loop ──
    while True:
        ui.separator()
        top_opts: list[tuple[str, str]] = []

        if save_dirs:
            for sd in save_dirs:
                # Quick peek at the slot name
                label = sd.name.replace("savegame", "Save ")
                top_opts.append((str(sd), f"Open {label}  [{sd.name}]"))
        else:
            ui.warn("No save game folders found.")

        top_opts.append(("settings", "Game Settings (graphics, language, audio…)"))
        top_opts.append(("mods", f"All Installed Mods ({len(all_mods)} found)"))
        top_opts.append(("path", "Change FS25 directory"))
        top_opts.append(("quit", "Quit"))

        action = ui.menu(top_opts, "Main Menu")

        if not action or action == "quit":
            ui.info("Goodbye.")
            break
        elif action == "settings":
            _game_settings_menu(game_settings)
        elif action == "mods":
            _global_mods_menu(all_mods, mods_dir)
        elif action == "path":
            new_path = ui.prompt("New FS25 directory path")
            if new_path:
                new_dir = Path(new_path).expanduser()
                if new_dir.exists():
                    fs25_dir = new_dir
                    gs_path = get_game_settings_path(fs25_dir)
                    game_settings = GameSettings.load(gs_path)
                    mods_dir = get_mods_dir(
                        fs25_dir,
                        game_settings.mods_override_dir if game_settings.mods_override_active else None,
                    )
                    all_mods = scan_mods_dir(mods_dir)
                    save_dirs = list_savegames(fs25_dir)
                    ui.success(f"Switched to: {fs25_dir}")
                else:
                    ui.error(f"Path not found: {new_dir}")
        else:
            # It's a save game path string
            save_path = Path(action)
            if save_path.exists():
                _savegame_menu(save_path, all_mods, mods_dir)
            else:
                ui.error("Save game folder not found.")
