"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
import time

from flagpoint.config import load_settings
from flagpoint.errors import FlagpointError
from flagpoint.llm import GatewayLLM

CHECK_MESSAGE = 'Reply with the JSON object {"ok": true} and nothing else.'


def llm_check() -> int:
    """Send one tiny request to the gateway and report the model and latency."""
    try:
        llm = GatewayLLM(load_settings())
        started = time.perf_counter()
        reply = llm.complete([{"role": "user", "content": CHECK_MESSAGE}])
        latency = time.perf_counter() - started
    except FlagpointError as error:
        print(f"llm-check failed: {error}", file=sys.stderr)
        return 1
    if not reply:
        print("llm-check failed: the gateway returned an empty reply", file=sys.stderr)
        return 1
    print(f"model: {llm.model}\nlatency: {latency:.2f} s")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="flagpoint",
        description="Find where a feature flag belongs in a Python project.",
    )
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("llm-check", help="send one small request to the model gateway")
    if parser.parse_args(argv).command == "llm-check":
        return llm_check()
    parser.print_help()
    return 0
