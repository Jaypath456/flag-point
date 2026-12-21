"""The command-line entry point."""

from __future__ import annotations

from flagpoint.cli import main


def test_no_arguments_prints_help(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out.startswith("usage: flagpoint")
