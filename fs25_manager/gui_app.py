"""
FS25 Settings Manager – CustomTkinter GUI
"""
import threading
from pathlib import Path
import customtkinter as ctk
from tkinter import filedialog, messagebox

from .paths import find_fs25_dir, get_game_settings_path, get_mods_dir, list_savegames
from .settings import KNOWN_SETTINGS, GameSettings
from .savegame import DIFFICULTY_LABELS, SaveGame
from .mods import Mod, disable_mod, enable_mod, scan_mods_dir

# ── theme ──────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

FS25_GREEN   = "#4a9c59"
FS25_DARK    = "#1a1a2e"
PANEL_BG     = "#16213e"
CARD_BG      = "#1f2b47"
TEXT_PRIMARY = "#e0e0e0"
TEXT_DIM     = "#888888"
RED_ACCENT   = "#c0392b"


# ══════════════════════════════════════════════════════════════════════════════
#  Reusable widgets
# ══════════════════════════════════════════════════════════════════════════════

class SectionLabel(ctk.CTkLabel):
    def __init__(self, parent, text, **kw):
        super().__init__(parent, text=text,
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=FS25_GREEN, **kw)


class FieldRow(ctk.CTkFrame):
    """A label + entry on one row."""
    def __init__(self, parent, label: str, value: str = "", width: int = 260, **kw):
        super().__init__(parent, fg_color="transparent", **kw)
        ctk.CTkLabel(self, text=label, width=180, anchor="w",
                     font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY
                     ).pack(side="left", padx=(0, 8))
        self.entry = ctk.CTkEntry(self, width=width, height=30,
                                  font=ctk.CTkFont(size=12))
        self.entry.insert(0, value)
        self.entry.pack(side="left")

    def get(self) -> str:
        return self.entry.get()

    def set(self, value: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, value)


class ToggleRow(ctk.CTkFrame):
    """A label + switch on one row."""
    def __init__(self, parent, label: str, value: bool = True, **kw):
        super().__init__(parent, fg_color="transparent", **kw)
        ctk.CTkLabel(self, text=label, width=180, anchor="w",
                     font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY
                     ).pack(side="left", padx=(0, 8))
        self.switch = ctk.CTkSwitch(self, text="", width=46,
                                    button_color=FS25_GREEN,
                                    progress_color=FS25_GREEN)
        if value:
            self.switch.select()
        else:
            self.switch.deselect()
        self.switch.pack(side="left")

    def get(self) -> bool:
        return self.switch.get() == 1


class StatusBar(ctk.CTkLabel):
    def __init__(self, parent, **kw):
        super().__init__(parent, text="Ready", anchor="w",
                         font=ctk.CTkFont(size=11), text_color=TEXT_DIM,
                         fg_color=PANEL_BG, **kw)

    def set(self, msg: str, color: str = TEXT_DIM) -> None:
        self.configure(text=msg, text_color=color)


# ══════════════════════════════════════════════════════════════════════════════
#  Save Games tab
# ══════════════════════════════════════════════════════════════════════════════

class SaveGamesTab(ctk.CTkFrame):
    def __init__(self, parent, app: "App", **kw):
        super().__init__(parent, fg_color="transparent", **kw)
        self.app = app
        self._save: SaveGame | None = None

        # Left: slot list
        left = ctk.CTkFrame(self, width=180, fg_color=PANEL_BG, corner_radius=8)
        left.pack(side="left", fill="y", padx=(0, 12), pady=4)
        left.pack_propagate(False)

        ctk.CTkLabel(left, text="Save Slots", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=FS25_GREEN).pack(pady=(12, 6), padx=10)

        self.slot_frame = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self.slot_frame.pack(fill="both", expand=True, padx=6, pady=4)

        # Right: detail panel
        self.detail = ctk.CTkScrollableFrame(self, fg_color=PANEL_BG, corner_radius=8)
        self.detail.pack(side="left", fill="both", expand=True, pady=4)

        self._show_placeholder()

    def _show_placeholder(self) -> None:
        for w in self.detail.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.detail, text="Select a save slot to edit",
                     text_color=TEXT_DIM, font=ctk.CTkFont(size=13)
                     ).pack(pady=60)

    def refresh(self, save_dirs: list[Path]) -> None:
        for w in self.slot_frame.winfo_children():
            w.destroy()

        if not save_dirs:
            ctk.CTkLabel(self.slot_frame, text="No saves found",
                         text_color=TEXT_DIM, font=ctk.CTkFont(size=11)).pack(pady=8)
            return

        for sd in save_dirs:
            label = sd.name.replace("savegame", "Save ")
            btn = ctk.CTkButton(
                self.slot_frame, text=label, anchor="w",
                font=ctk.CTkFont(size=12),
                fg_color=CARD_BG, hover_color=FS25_GREEN,
                height=34, corner_radius=6,
                command=lambda p=sd: self._load_slot(p)
            )
            btn.pack(fill="x", pady=3)

        self._show_placeholder()

    def _load_slot(self, save_dir: Path) -> None:
        self.app.status.set(f"Loading {save_dir.name}…", TEXT_DIM)
        self._save = SaveGame.load(save_dir)
        self._render_detail()
        self.app.status.set(f"Loaded {save_dir.name}", FS25_GREEN)

    def _render_detail(self) -> None:
        save = self._save
        if save is None:
            return
        for w in self.detail.winfo_children():
            w.destroy()

        pad = {"padx": 20, "pady": 4}

        # ── header ──
        ctk.CTkLabel(self.detail,
                     text=save.slot,
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=TEXT_PRIMARY
                     ).pack(anchor="w", padx=20, pady=(16, 2))
        ctk.CTkLabel(self.detail,
                     text=f"Map: {save.map_title or 'unknown'}",
                     font=ctk.CTkFont(size=11), text_color=TEXT_DIM
                     ).pack(anchor="w", padx=20, pady=(0, 12))

        # ── career settings ──
        SectionLabel(self.detail, "Career Settings").pack(anchor="w", **pad)

        self._player_row = FieldRow(self.detail, "Player Name", save.player_name)
        self._player_row.pack(anchor="w", **pad)

        diff_frame = ctk.CTkFrame(self.detail, fg_color="transparent")
        diff_frame.pack(anchor="w", **pad)
        ctk.CTkLabel(diff_frame, text="Difficulty", width=180, anchor="w",
                     font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY
                     ).pack(side="left", padx=(0, 8))
        self._diff_var = ctk.StringVar(value=save.difficulty_label())
        ctk.CTkOptionMenu(diff_frame, variable=self._diff_var,
                          values=list(DIFFICULTY_LABELS.values()),
                          width=160, height=30,
                          font=ctk.CTkFont(size=12),
                          button_color=FS25_GREEN,
                          fg_color=CARD_BG
                          ).pack(side="left")

        self._grass_row = ToggleRow(self.detail, "Grass Mowing", save.grass_mowing)
        self._grass_row.pack(anchor="w", **pad)

        # ── farm settings ──
        SectionLabel(self.detail, "Farm").pack(anchor="w", padx=20, pady=(18, 4))

        farm = save.summary_farm()
        if farm:
            self._farm_name_row = FieldRow(self.detail, "Farm Name", farm.name)
            self._farm_name_row.pack(anchor="w", **pad)

            self._money_row = FieldRow(self.detail, "Money ($)", str(int(farm.money)))
            self._money_row.pack(anchor="w", **pad)

            self._loan_row = FieldRow(self.detail, "Loan ($)", str(int(farm.loan)))
            self._loan_row.pack(anchor="w", **pad)
        else:
            ctk.CTkLabel(self.detail, text="No farm data found",
                         text_color=TEXT_DIM, font=ctk.CTkFont(size=11)
                         ).pack(anchor="w", **pad)

        # ── active mods ──
        SectionLabel(self.detail, f"Active Mods in this Save ({len(save.active_mod_names)})").pack(
            anchor="w", padx=20, pady=(18, 4))
        if save.active_mod_names:
            mod_frame = ctk.CTkScrollableFrame(self.detail, height=120,
                                               fg_color=CARD_BG, corner_radius=6)
            mod_frame.pack(fill="x", padx=20, pady=(0, 4))
            for name in sorted(save.active_mod_names):
                ctk.CTkLabel(mod_frame, text=f"  {name}",
                             font=ctk.CTkFont(size=11), text_color=TEXT_PRIMARY,
                             anchor="w").pack(fill="x", pady=1)
        else:
            ctk.CTkLabel(self.detail, text="No mods recorded in this save",
                         text_color=TEXT_DIM, font=ctk.CTkFont(size=11)
                         ).pack(anchor="w", **pad)

        # ── save button ──
        ctk.CTkButton(
            self.detail, text="Save Changes", height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=FS25_GREEN, hover_color="#3a7a46",
            command=self._save_changes
        ).pack(anchor="w", padx=20, pady=(20, 16))

    def _save_changes(self) -> None:
        save = self._save
        if save is None:
            return

        # Career
        save.set_player_name(self._player_row.get())
        diff_label = self._diff_var.get()
        diff_key = next(k for k, v in DIFFICULTY_LABELS.items() if v == diff_label)
        save.set_difficulty(diff_key)
        save.set_grass_mowing(self._grass_row.get())

        # Farm
        farm = save.summary_farm()
        if farm and hasattr(self, "_farm_name_row"):
            save.set_farm_name(farm.farm_id, self._farm_name_row.get())
            try:
                save.set_farm_money(farm.farm_id, float(self._money_row.get()))
                save.set_farm_loan(farm.farm_id, float(self._loan_row.get()))
            except ValueError:
                messagebox.showerror("Invalid Value", "Money and Loan must be numbers.")
                return

        ok_career = save.save_career() if save._career_tree else True
        ok_farms  = save.save_farms()  if save._farms_tree  else True

        if ok_career and ok_farms:
            self.app.status.set("Changes saved successfully.", FS25_GREEN)
            messagebox.showinfo("Saved", "Save game updated successfully.")
        else:
            self.app.status.set("Some files could not be saved.", RED_ACCENT)
            messagebox.showwarning("Partial Save", "Some files could not be written.")


# ══════════════════════════════════════════════════════════════════════════════
#  Mods tab
# ══════════════════════════════════════════════════════════════════════════════

class ModsTab(ctk.CTkFrame):
    def __init__(self, parent, app: "App", **kw):
        super().__init__(parent, fg_color="transparent", **kw)
        self.app = app
        self._mods: list[Mod] = []

        # toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(4, 8))

        ctk.CTkLabel(toolbar, text="Search:",
                     font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY
                     ).pack(side="left", padx=(0, 6))
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._apply_filter())
        ctk.CTkEntry(toolbar, textvariable=self._search_var, width=220, height=30,
                     placeholder_text="filter by name…"
                     ).pack(side="left")

        ctk.CTkButton(toolbar, text="Refresh", width=90, height=30,
                      fg_color=CARD_BG, hover_color=FS25_GREEN,
                      font=ctk.CTkFont(size=12),
                      command=self._refresh
                      ).pack(side="left", padx=10)

        self._count_label = ctk.CTkLabel(toolbar, text="",
                                         font=ctk.CTkFont(size=11),
                                         text_color=TEXT_DIM)
        self._count_label.pack(side="left")

        # column headers
        header = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=6, height=32)
        header.pack(fill="x", pady=(0, 2))
        header.pack_propagate(False)
        for text, w in [("Mod Name", 320), ("Version", 80), ("Author", 200), ("Status", 100)]:
            ctk.CTkLabel(header, text=text, width=w, anchor="w",
                         font=ctk.CTkFont(size=11, weight="bold"),
                         text_color=FS25_GREEN
                         ).pack(side="left", padx=8)

        # scrollable list
        self._list = ctk.CTkScrollableFrame(self, fg_color=PANEL_BG, corner_radius=8)
        self._list.pack(fill="both", expand=True)

    def refresh(self, mods: list[Mod]) -> None:
        self._mods = mods
        self._apply_filter()

    def _refresh(self) -> None:
        self.app.reload_mods()

    def _apply_filter(self) -> None:
        query = self._search_var.get().lower()
        filtered = [m for m in self._mods
                    if query in m.display_name.lower() or query in m.name.lower()]
        self._render(filtered)

    def _render(self, mods: list[Mod]) -> None:
        for w in self._list.winfo_children():
            w.destroy()

        enabled  = sum(1 for m in self._mods if m.enabled)
        disabled = len(self._mods) - enabled
        self._count_label.configure(
            text=f"{len(self._mods)} mods  •  {enabled} enabled  •  {disabled} disabled"
        )

        if not mods:
            ctk.CTkLabel(self._list,
                         text="No mods found. Check the mods directory path." if not self._mods
                              else "No mods match your search.",
                         text_color=TEXT_DIM, font=ctk.CTkFont(size=13)
                         ).pack(pady=40)
            return

        for mod in mods:
            row = ctk.CTkFrame(self._list, fg_color=CARD_BG, corner_radius=6, height=40)
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)

            ctk.CTkLabel(row, text=mod.display_name or mod.name, width=320,
                         anchor="w", font=ctk.CTkFont(size=12),
                         text_color=TEXT_PRIMARY
                         ).pack(side="left", padx=(10, 4))
            ctk.CTkLabel(row, text=mod.version or "?", width=80,
                         anchor="w", font=ctk.CTkFont(size=11),
                         text_color=TEXT_DIM
                         ).pack(side="left", padx=4)
            ctk.CTkLabel(row, text=mod.author or "?", width=200,
                         anchor="w", font=ctk.CTkFont(size=11),
                         text_color=TEXT_DIM
                         ).pack(side="left", padx=4)

            sw = ctk.CTkSwitch(row, text="Enabled" if mod.enabled else "Disabled",
                               width=100,
                               button_color=FS25_GREEN,
                               progress_color=FS25_GREEN,
                               font=ctk.CTkFont(size=11),
                               command=lambda m=mod, s=None: self._toggle_mod(m))
            if mod.enabled:
                sw.select()
            else:
                sw.deselect()
            # store reference so we can update label
            sw.configure(command=lambda m=mod, widget=sw: self._toggle_mod(m, widget))
            sw.pack(side="left", padx=8)

    def _toggle_mod(self, mod: Mod, widget: ctk.CTkSwitch | None = None) -> None:
        mods_dir = self.app.mods_dir
        if mods_dir is None:
            return
        if mod.enabled:
            ok = disable_mod(mod, mods_dir)
            label = "Disabled"
        else:
            ok = enable_mod(mod, mods_dir)
            label = "Enabled"
        if ok:
            if widget:
                widget.configure(text=label)
            self.app.status.set(
                f"{'Disabled' if not mod.enabled else 'Enabled'} {mod.display_name}",
                FS25_GREEN
            )
            self._apply_filter()
        else:
            messagebox.showerror("Error", f"Could not toggle mod. Check file permissions.")
            self.app.status.set("Failed to toggle mod.", RED_ACCENT)


# ══════════════════════════════════════════════════════════════════════════════
#  Game Settings tab
# ══════════════════════════════════════════════════════════════════════════════

class GameSettingsTab(ctk.CTkFrame):
    def __init__(self, parent, app: "App", **kw):
        super().__init__(parent, fg_color="transparent", **kw)
        self.app = app
        self._gs: GameSettings | None = None
        self._rows: dict[str, FieldRow | ToggleRow] = {}

        # toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", pady=(4, 8))
        ctk.CTkButton(toolbar, text="Save Settings", height=32,
                      font=ctk.CTkFont(size=12, weight="bold"),
                      fg_color=FS25_GREEN, hover_color="#3a7a46",
                      command=self._save
                      ).pack(side="left")

        # scrollable settings list
        self._scroll = ctk.CTkScrollableFrame(self, fg_color=PANEL_BG, corner_radius=8)
        self._scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(self._scroll, text="Load a save directory first.",
                     text_color=TEXT_DIM, font=ctk.CTkFont(size=13)
                     ).pack(pady=40)

    def refresh(self, gs: GameSettings) -> None:
        self._gs = gs
        self._rows.clear()
        for w in self._scroll.winfo_children():
            w.destroy()

        if not gs.is_loaded():
            ctk.CTkLabel(self._scroll,
                         text="gameSettings.xml not found in the selected directory.",
                         text_color=RED_ACCENT, font=ctk.CTkFont(size=12)
                         ).pack(pady=40)
            return

        # Group into categories
        groups = {
            "Audio":       [s for s in KNOWN_SETTINGS if "Volume" in s[0]],
            "Display":     [s for s in KNOWN_SETTINGS if any(k in s[0] for k in
                             ("Resolution", "Fullscreen", "VSync", "FPS", "Framerate"))],
            "Graphics":    [s for s in KNOWN_SETTINGS if any(k in s[0] for k in
                             ("Shadow", "SSAO", "Texture", "Foliage", "Terrain", "LOD", "View"))],
            "General":     [s for s in KNOWN_SETTINGS if any(k in s[0] for k in
                             ("Language", "Auto-Save", "Steam", "Show FPS"))],
        }
        shown: set[str] = set()

        for group_name, settings in groups.items():
            if not settings:
                continue
            SectionLabel(self._scroll, group_name).pack(
                anchor="w", padx=16, pady=(14, 4))
            for display_name, key in settings:
                val = gs.get(key, "")
                row = FieldRow(self._scroll, display_name, val, width=200)
                row.pack(anchor="w", padx=16, pady=2)
                self._rows[key] = row
                shown.add(key)

        # Mods override
        SectionLabel(self._scroll, "Mods Directory Override").pack(
            anchor="w", padx=16, pady=(14, 4))
        self._mods_active = ToggleRow(self._scroll, "Override Active", gs.mods_override_active)
        self._mods_active.pack(anchor="w", padx=16, pady=2)
        self._mods_dir_row = FieldRow(self._scroll, "Custom Mods Path",
                                      gs.mods_override_dir, width=340)
        self._mods_dir_row.pack(anchor="w", padx=16, pady=2)

    def _save(self) -> None:
        if self._gs is None:
            return
        for key, row in self._rows.items():
            self._gs.set(key, row.get())
        active = self._mods_active.get()
        directory = self._mods_dir_row.get() if active else ""
        self._gs.set_mods_override(active, directory)
        if self._gs.save():
            self.app.status.set("Game settings saved.", FS25_GREEN)
            messagebox.showinfo("Saved", "gameSettings.xml updated.")
        else:
            self.app.status.set("Could not save gameSettings.xml.", RED_ACCENT)
            messagebox.showerror("Error", "Could not write gameSettings.xml.")


# ══════════════════════════════════════════════════════════════════════════════
#  Main App window
# ══════════════════════════════════════════════════════════════════════════════

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("FS25 Settings Manager")
        self.geometry("1020x680")
        self.minsize(820, 540)
        self.configure(fg_color=FS25_DARK)

        self.fs25_dir: Path | None = None
        self.mods_dir: Path | None = None
        self._all_mods: list[Mod] = []
        self._game_settings: GameSettings | None = None
        self._save_dirs: list[Path] = []

        self._build_ui()
        self._auto_detect()

    # ── build ────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        # ── top bar ──
        topbar = ctk.CTkFrame(self, height=52, fg_color=PANEL_BG, corner_radius=0)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        ctk.CTkLabel(topbar,
                     text="⚙  FS25 Settings Manager",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=FS25_GREEN
                     ).pack(side="left", padx=16)

        ctk.CTkButton(topbar, text="Browse…", width=80, height=30,
                      font=ctk.CTkFont(size=12),
                      fg_color=CARD_BG, hover_color=FS25_GREEN,
                      command=self._browse
                      ).pack(side="right", padx=12)

        self._dir_label = ctk.CTkLabel(topbar, text="Detecting…",
                                       font=ctk.CTkFont(size=11),
                                       text_color=TEXT_DIM)
        self._dir_label.pack(side="right", padx=(0, 8))

        # ── tab view ──
        self.tabs = ctk.CTkTabview(self, fg_color=FS25_DARK,
                                   segmented_button_selected_color=FS25_GREEN,
                                   segmented_button_selected_hover_color="#3a7a46",
                                   segmented_button_unselected_color=PANEL_BG,
                                   text_color=TEXT_PRIMARY)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(8, 0))

        for name in ("Save Games", "Mods", "Game Settings"):
            self.tabs.add(name)

        self.save_tab     = SaveGamesTab(self.tabs.tab("Save Games"), self)
        self.save_tab.pack(fill="both", expand=True)

        self.mods_tab     = ModsTab(self.tabs.tab("Mods"), self)
        self.mods_tab.pack(fill="both", expand=True)

        self.settings_tab = GameSettingsTab(self.tabs.tab("Game Settings"), self)
        self.settings_tab.pack(fill="both", expand=True)

        # ── status bar ──
        self.status = StatusBar(self)
        self.status.pack(fill="x", side="bottom", padx=0, ipady=4)

    # ── directory detection ───────────────────────────────────────────────────

    def _auto_detect(self) -> None:
        def _worker():
            detected = find_fs25_dir()
            self.after(0, lambda: self._load_dir(detected))
        threading.Thread(target=_worker, daemon=True).start()

    def _browse(self) -> None:
        path = filedialog.askdirectory(title="Select FarmingSimulator2025 folder")
        if path:
            self._load_dir(Path(path))

    def _load_dir(self, fs25_dir: Path | None) -> None:
        if fs25_dir is None or not fs25_dir.exists():
            self._dir_label.configure(text="Not found – click Browse…", text_color=RED_ACCENT)
            self.status.set("FS25 directory not found. Use Browse to locate it.", RED_ACCENT)
            return

        self.fs25_dir = fs25_dir
        self._dir_label.configure(
            text=str(fs25_dir)[-60:] if len(str(fs25_dir)) > 60 else str(fs25_dir),
            text_color=TEXT_DIM
        )

        # Game settings
        gs_path = get_game_settings_path(fs25_dir)
        self._game_settings = GameSettings.load(gs_path)
        self.settings_tab.refresh(self._game_settings)

        # Mods dir
        self.mods_dir = get_mods_dir(
            fs25_dir,
            self._game_settings.mods_override_dir if self._game_settings.mods_override_active else None
        )
        self.reload_mods()

        # Save games
        self._save_dirs = list_savegames(fs25_dir)
        self.save_tab.refresh(self._save_dirs)

        n_saves = len(self._save_dirs)
        n_mods  = len(self._all_mods)
        self.status.set(
            f"Loaded: {n_saves} save slot(s), {n_mods} mod(s)  –  {fs25_dir}",
            FS25_GREEN
        )

    def reload_mods(self) -> None:
        if self.mods_dir is None:
            return
        self._all_mods = scan_mods_dir(self.mods_dir)
        self.mods_tab.refresh(self._all_mods)


# ── entry point ──────────────────────────────────────────────────────────────

def run_gui(fs25_dir_override: str | None = None) -> None:
    app = App()
    if fs25_dir_override:
        app.after(100, lambda: app._load_dir(Path(fs25_dir_override).expanduser()))
    app.mainloop()
