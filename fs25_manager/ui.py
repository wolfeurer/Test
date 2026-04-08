"""
Rich-based terminal UI helpers.
"""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

console = Console()


# ──────────────────────────── generic helpers ──────────────────────────────

def header(title: str, subtitle: str = "") -> None:
    lines = f"[bold green]{title}[/bold green]"
    if subtitle:
        lines += f"\n[dim]{subtitle}[/dim]"
    console.print(Panel(lines, box=box.DOUBLE_EDGE, border_style="green"))


def section(title: str) -> None:
    console.print(f"\n[bold yellow]── {title} ──[/bold yellow]")


def success(msg: str) -> None:
    console.print(f"[bold green]✓[/bold green] {msg}")


def error(msg: str) -> None:
    console.print(f"[bold red]✗[/bold red] {msg}")


def info(msg: str) -> None:
    console.print(f"[cyan]i[/cyan] {msg}")


def warn(msg: str) -> None:
    console.print(f"[yellow]![/yellow] {msg}")


def separator() -> None:
    console.print("[dim]" + "─" * 60 + "[/dim]")


# ──────────────────────────── input helpers ─────────────────────────────────

def prompt(label: str, default: str = "") -> str:
    """Simple text prompt with an optional default."""
    suffix = f" [dim](default: {default})[/dim]" if default else ""
    console.print(f"[bold]{label}[/bold]{suffix}: ", end="")
    try:
        value = input()
    except (EOFError, KeyboardInterrupt):
        return default
    return value.strip() if value.strip() else default


def confirm(label: str, default: bool = True) -> bool:
    yn = "[Y/n]" if default else "[y/N]"
    console.print(f"[bold]{label}[/bold] {yn}: ", end="")
    try:
        answer = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        return default
    if not answer:
        return default
    return answer in ("y", "yes")


def menu(options: list[tuple[str, str]], title: str = "Choose an option") -> str:
    """
    Display a numbered menu and return the key of the chosen option.
    *options* is a list of (key, label) pairs.
    Returns "" on invalid input or quit.
    """
    section(title)
    for i, (key, label) in enumerate(options, 1):
        console.print(f"  [bold cyan]{i}[/bold cyan]. {label}")
    console.print(f"  [bold cyan]0[/bold cyan]. [dim]Back / Cancel[/dim]")
    console.print("\n[bold]Enter choice[/bold]: ", end="")
    try:
        choice = input().strip()
    except (EOFError, KeyboardInterrupt):
        return ""
    if choice == "0":
        return ""
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(options):
            return options[idx][0]
    except ValueError:
        pass
    error("Invalid choice.")
    return ""


# ──────────────────────────── display helpers ────────────────────────────────

def show_settings_table(settings: dict[str, str], known: list[tuple[str, str]]) -> None:
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=4)
    table.add_column("Setting", style="bold")
    table.add_column("Value", style="cyan")

    displayed_keys: set[str] = set()
    for i, (display_name, key) in enumerate(known, 1):
        value = settings.get(key, "[dim]not set[/dim]")
        table.add_row(str(i), display_name, value)
        displayed_keys.add(key)

    console.print(table)


def show_mods_table(mods: list, active_names: set[str] | None = None) -> None:
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=4)
    table.add_column("Mod Name", style="bold", min_width=30)
    table.add_column("Version", style="cyan", width=10)
    table.add_column("Author", style="dim", min_width=20)
    table.add_column("Installed", width=10)
    if active_names is not None:
        table.add_column("In Save", width=10)

    for i, mod in enumerate(mods, 1):
        installed_txt = "[green]Enabled[/green]" if mod.enabled else "[red]Disabled[/red]"
        row = [
            str(i),
            mod.display_name or mod.name,
            mod.version or "?",
            mod.author or "?",
            installed_txt,
        ]
        if active_names is not None:
            in_save = "[green]Yes[/green]" if mod.name in active_names else "[dim]No[/dim]"
            row.append(in_save)
        table.add_row(*row)

    console.print(table)


def show_farms_table(farms: list) -> None:
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim", width=5)
    table.add_column("Farm Name", style="bold", min_width=20)
    table.add_column("Money", style="green", width=16)
    table.add_column("Loan", style="red", width=16)

    for farm in farms:
        table.add_row(farm.farm_id, farm.name, farm.display_money(), farm.display_loan())

    console.print(table)
