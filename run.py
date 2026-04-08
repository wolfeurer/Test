#!/usr/bin/env python3
"""
Entry point for the FS25 Settings Manager.

Usage:
    python run.py                      # launch GUI (default)
    python run.py --dir /path/to/FS25  # specify FS25 documents directory
    python run.py --cli                # use terminal (command-line) mode instead
"""
import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="fs25-manager",
        description="Farming Simulator 25 – Settings & Mod Manager",
    )
    parser.add_argument(
        "--dir",
        metavar="PATH",
        help="Path to your FarmingSimulator2025 documents directory",
        default=None,
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run in terminal (command-line) mode instead of the GUI",
    )
    args = parser.parse_args()

    try:
        if args.cli:
            from fs25_manager.main import run
            run(fs25_dir_override=args.dir)
        else:
            from fs25_manager.gui_app import run_gui
            run_gui(fs25_dir_override=args.dir)
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(0)


if __name__ == "__main__":
    main()
