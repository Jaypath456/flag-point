"""Command-line interface. No commands yet; this only shows the help text."""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="flagpoint",
        description="Find where a feature flag belongs in a Python project.",
    )
    parser.parse_args(argv)
    parser.print_help()
    return 0
