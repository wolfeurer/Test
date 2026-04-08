#!/usr/bin/env python3
"""
Entry point for the FS25 Settings Manager.

Usage:
    python run.py                      # auto-detect FS25 directory
    python run.py --dir /path/to/FS25  # specify FS25 documents directory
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
    args = parser.parse_args()

    try:
        from fs25_manager.main import run
        run(fs25_dir_override=args.dir)
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(0)


if __name__ == "__main__":
    main()
