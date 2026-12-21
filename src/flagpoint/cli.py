"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
import time
from typing import get_args

from flagpoint.config import load_settings
from flagpoint.errors import FlagpointError
from flagpoint.fake_llm import Scenario, ScriptedLLM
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


def run(args: argparse.Namespace) -> int:
    """Run the agent once and print the result."""
    from flagpoint.graph import run_agent  # langgraph is slow to import; llm-check skips it

    print(f"Mode: {args.mode}")
    if args.mode == "offline":
        print("Offline mode replays scripted answers; it does not measure accuracy.")
    llm = ScriptedLLM(args.scenario) if args.mode == "offline" else None
    try:
        outcome = run_agent(args.project, args.feature, args.hint, mode=args.mode, llm=llm,
                            progress=lambda line: print(line, file=sys.stderr, flush=True))
    except OSError:
        print("error: could not write the run trace in logs/", file=sys.stderr)
        return 1
    print(outcome.render())
    print(verdict_line(outcome.status, outcome.state["halt_reason"]))
    if outcome.status == "awaiting_review":
        return 0
    return 2 if outcome.status in ("invalid_input", "config_error") else 1


def verdict_line(status: str, reason: str | None) -> str:
    """The last line. SUCCESS only means a checked draft that nobody has reviewed."""
    if status == "awaiting_review":
        return "SUCCESS - the plan passed every check and awaits human review"
    if status == "refused":
        return f"REFUSED - {reason}; no model was called"
    if status == "halted":
        return "BLOCKED - an unsafe request was stopped before it ran"
    return f"FAILED - {status}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flagpoint",
        description="Find where a feature flag belongs in a Python project.",
    )
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("llm-check", help="send one small request to the model gateway")
    agent = commands.add_parser("run", help="draft a gate plan for one feature of one project")
    agent.add_argument("--project", required=True, help="a project id from projects/manifest.json")
    agent.add_argument("--feature", required=True, help="one feature, such as discount_codes")
    agent.add_argument("--hint", help="optional free text, at most 200 characters")
    agent.add_argument("--mode", choices=["offline", "live"], default="offline",
                       help="offline (default) uses the scripted model; live calls the gateway")
    agent.add_argument("--scenario", choices=get_args(Scenario), default="normal",
                       help="scripted failure scenario, offline only")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "llm-check":
        return llm_check()
    if args.command == "run":
        if args.mode == "live" and args.scenario != "normal":
            parser.error("--scenario requires --mode offline")
        return run(args)
    parser.print_help()
    return 0
