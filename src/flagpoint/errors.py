"""Exception types shared across the package."""

from __future__ import annotations


class FlagpointError(Exception):
    """Base class for all Flagpoint errors."""


class PathViolation(FlagpointError):
    """A file path escaped its allowed root or targeted a forbidden folder."""


class ConfigError(FlagpointError):
    """Required configuration is missing or invalid."""


class UnknownProject(FlagpointError):
    """A project id is not registered in the manifest."""


class ChecksumMismatch(FlagpointError):
    """A project's files do not match the manifest."""
