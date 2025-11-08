"""
Gitty Up - A CLI tool to recursively update git repositories.

This package provides functionality to scan directory trees for git repositories
and automatically run git pull operations on them.
"""

__version__ = "0.1.0"
__author__ = "Simone Dalla"
__license__ = "MIT"

from gittyupper.exceptions import (
    ConfigurationError,
    GitCommandError,
    GitTimeoutError,
    GittyUpperError,
    InvalidPathError,
)

__all__ = [
    "ConfigurationError",
    "GitCommandError",
    "GitTimeoutError",
    "GittyUpperError",
    "InvalidPathError",
    "__version__",
]
