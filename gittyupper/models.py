"""
Data models and types for gittyupper.

This module contains all dataclasses, enums, and type definitions.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


class PullStatus(StrEnum):
    """Status of a git pull operation."""

    SUCCESS = "success"
    ALREADY_UPDATED = "already_updated"
    FAST_FORWARD = "fast_forward"
    CONFLICT = "conflict"
    ERROR = "error"
    UNCOMMITTED_CHANGES = "uncommitted_changes"
    NO_REMOTE = "no_remote"
    AUTH_FAILED = "auth_failed"
    TIMEOUT = "timeout"
    SKIPPED = "skipped"


class OutputFormat(StrEnum):
    """Output format for displaying results."""

    TREE = "tree"
    FLAT = "flat"
    JSON = "json"


@dataclass
class RepositoryInfo:
    """Information about a discovered git repository."""

    path: Path
    current_branch: str | None = None
    has_uncommitted_changes: bool = False
    remote_urls: list[str] = field(default_factory=list)
    is_detached: bool = False

    def __str__(self) -> str:
        """String representation of repository info."""
        branch_info = f"[{self.current_branch}]" if self.current_branch else "[detached]"
        return f"{self.path} {branch_info}"

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "path": str(self.path),
            "current_branch": self.current_branch,
            "has_uncommitted_changes": self.has_uncommitted_changes,
            "remote_urls": self.remote_urls,
            "is_detached": self.is_detached,
        }


@dataclass
class PullResult:
    """Result of a git pull operation on a repository."""

    repo: RepositoryInfo
    status: PullStatus
    message: str
    files_changed: int | None = None
    insertions: int | None = None
    deletions: int | None = None
    duration: float = 0.0
    error_detail: str | None = None

    @property
    def is_success(self) -> bool:
        """Check if the pull was successful."""
        return self.status in (
            PullStatus.SUCCESS,
            PullStatus.ALREADY_UPDATED,
            PullStatus.FAST_FORWARD,
        )

    @property
    def is_error(self) -> bool:
        """Check if the pull resulted in an error."""
        return self.status in (
            PullStatus.ERROR,
            PullStatus.CONFLICT,
            PullStatus.AUTH_FAILED,
            PullStatus.TIMEOUT,
        )

    @property
    def is_skipped(self) -> bool:
        """Check if the pull was skipped."""
        return self.status in (
            PullStatus.UNCOMMITTED_CHANGES,
            PullStatus.NO_REMOTE,
            PullStatus.SKIPPED,
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "repository": self.repo.to_dict(),
            "status": self.status,
            "message": self.message,
            "files_changed": self.files_changed,
            "insertions": self.insertions,
            "deletions": self.deletions,
            "duration": self.duration,
            "error_detail": self.error_detail,
            "is_success": self.is_success,
            "is_error": self.is_error,
            "is_skipped": self.is_skipped,
        }


@dataclass
class ScanResult:
    """Complete result of scanning and updating repositories."""

    repositories: list[RepositoryInfo]
    pull_results: list[PullResult]
    total_time: float
    errors: list[str] = field(default_factory=list)

    @property
    def total_repos(self) -> int:
        """Total number of repositories found."""
        return len(self.repositories)

    @property
    def successful_pulls(self) -> int:
        """Number of successful pulls."""
        return sum(1 for r in self.pull_results if r.is_success)

    @property
    def failed_pulls(self) -> int:
        """Number of failed pulls."""
        return sum(1 for r in self.pull_results if r.is_error)

    @property
    def skipped_pulls(self) -> int:
        """Number of skipped pulls."""
        return sum(1 for r in self.pull_results if r.is_skipped)


@dataclass
class ScanOptions:
    """Options for scanning directories."""

    max_depth: int | None = None
    exclusions: list[str] = field(default_factory=list)
    inclusions: list[str] = field(default_factory=list)
    follow_symlinks: bool = False


@dataclass
class GitOptions:
    """Options for git operations."""

    timeout: int = 30
    pull_args: list[str] = field(default_factory=lambda: ["--all"])
    dry_run: bool = False


@dataclass
class OutputOptions:
    """Options for output formatting."""

    color: bool = True
    verbose: bool = False
    quiet: bool = False
    format: OutputFormat = OutputFormat.TREE
    show_progress: bool = True


@dataclass
class Configuration:
    """Complete configuration for gittyupper."""

    scan_options: ScanOptions = field(default_factory=ScanOptions)
    git_options: GitOptions = field(default_factory=GitOptions)
    output_options: OutputOptions = field(default_factory=OutputOptions)
    concurrency: int = 4


# Type aliases
RepoPath = Path
GitCommand = list[str]

# Constants
DEFAULT_EXCLUSIONS = [
    "node_modules",
    ".venv",
    "venv",
    ".tox",
    "build",
    "dist",
    "__pycache__",
    ".git",
    "*.egg-info",
    "target",
]

DEFAULT_TIMEOUT = 30
DEFAULT_CONCURRENCY = 4
MAX_DEPTH_DEFAULT = None
