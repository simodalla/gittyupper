"""
Custom exceptions for gittyupper.

This module defines the exception hierarchy for error handling.
"""

from pathlib import Path


class GittyUpperError(Exception):
    """Base exception for all gittyupper errors."""

    pass


class ConfigurationError(GittyUpperError):
    """Configuration file or validation errors."""

    pass


class InvalidPathError(GittyUpperError):
    """Invalid root path provided."""

    pass


class GitCommandError(GittyUpperError):
    """Git command execution error."""

    def __init__(self, message: str, repo_path: Path, returncode: int) -> None:
        self.repo_path = repo_path
        self.returncode = returncode
        super().__init__(message)


class GitTimeoutError(GitCommandError):
    """Git command timed out."""

    pass
