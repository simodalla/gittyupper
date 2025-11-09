"""
Directory scanning and repository discovery.

This module handles traversing directory trees and identifying git repositories.
"""

import fnmatch
from pathlib import Path

from gittyupper.models import DEFAULT_EXCLUSIONS, RepositoryInfo, ScanOptions


def is_git_repository(path: Path) -> bool:
    """
    Check if a directory contains a .git folder.

    Args:
        path: Directory path to check

    Returns:
        True if the directory is a git repository
    """
    git_dir = path / ".git"
    return git_dir.exists() and git_dir.is_dir()


def should_skip_directory(
    path: Path, exclusions: list[str], base_path: Path | None = None
) -> bool:
    """
    Determine if a directory should be skipped during scanning.

    Args:
        path: Directory path to check
        exclusions: List of exclusion patterns (supports wildcards)
        base_path: Base path for relative pattern matching

    Returns:
        True if the directory should be skipped
    """
    dir_name = path.name

    # Quick check: common exclusions
    if dir_name in DEFAULT_EXCLUSIONS:
        return True

    # Check user-provided exclusion patterns
    for pattern in exclusions:
        # Direct name match
        if fnmatch.fnmatch(dir_name, pattern):
            return True

        # Full path match (if base_path provided)
        if base_path:
            try:
                rel_path = path.relative_to(base_path)
                if fnmatch.fnmatch(str(rel_path), pattern):
                    return True
            except ValueError:
                # path is not relative to base_path
                pass

    return False


def matches_inclusion(path: Path, inclusions: list[str], base_path: Path | None = None) -> bool:
    """
    Check if a directory matches any inclusion pattern.

    Args:
        path: Directory path to check
        inclusions: List of inclusion patterns (supports wildcards)
        base_path: Base path for relative pattern matching

    Returns:
        True if the directory matches an inclusion pattern, or if no inclusions specified
    """
    # If no inclusions specified, include everything
    if not inclusions:
        return True

    dir_name = path.name

    # Check inclusion patterns
    for pattern in inclusions:
        # Direct name match
        if fnmatch.fnmatch(dir_name, pattern):
            return True

        # Full path match (if base_path provided)
        if base_path:
            try:
                rel_path = path.relative_to(base_path)
                if fnmatch.fnmatch(str(rel_path), pattern):
                    return True
            except ValueError:
                pass

    return False


def _get_current_depth(path: Path, root: Path) -> int:
    """
    Calculate the current depth relative to root.

    Args:
        path: Current path
        root: Root path

    Returns:
        Depth level (0 for root)
    """
    try:
        rel_path = path.relative_to(root)
        return len(rel_path.parts)
    except ValueError:
        return 0


def scan_directory(root: Path, options: ScanOptions) -> list[RepositoryInfo]:
    """
    Scan a directory tree for git repositories (synchronous version).

    Args:
        root: Root directory to start scanning
        options: Scanning options (depth, exclusions, etc.)

    Returns:
        List of discovered git repositories

    Raises:
        InvalidPathError: If root path doesn't exist or isn't accessible
    """
    from gittyupper.exceptions import InvalidPathError

    if not root.exists():
        raise InvalidPathError(f"Path does not exist: {root}")

    if not root.is_dir():
        raise InvalidPathError(f"Path is not a directory: {root}")

    repositories: list[RepositoryInfo] = []
    seen_paths: set[Path] = set()

    # Combine DEFAULT_EXCLUSIONS with user exclusions
    all_exclusions = list(set(DEFAULT_EXCLUSIONS + options.exclusions))

    def _scan_recursive(current_path: Path, depth: int) -> None:
        """Recursively scan directories."""
        # Check depth limit
        if options.max_depth is not None and depth > options.max_depth:
            return

        # Handle symlinks
        if current_path.is_symlink():
            if not options.follow_symlinks:
                return
            # Detect symlink loops
            resolved = current_path.resolve()
            if resolved in seen_paths:
                return
            seen_paths.add(resolved)

        # Check if current path is a git repository
        if is_git_repository(current_path):
            # Check inclusion patterns
            if matches_inclusion(current_path, options.inclusions, root):
                repo_info = RepositoryInfo(path=current_path)
                repositories.append(repo_info)
            # Don't recurse into git repositories
            return

        # Scan subdirectories
        try:
            for item in current_path.iterdir():
                if not item.is_dir():
                    continue

                # Skip excluded directories
                if should_skip_directory(item, all_exclusions, root):
                    continue

                # Recursively scan subdirectory
                _scan_recursive(item, depth + 1)

        except PermissionError:
            # Skip directories we don't have permission to read
            pass
        except OSError:
            # Skip directories with other OS errors
            pass

    # Start recursive scan from root
    _scan_recursive(root, 0)

    return repositories


def get_repository_info(repo_path: Path) -> RepositoryInfo:
    """
    Gather detailed information about a git repository.

    This is a basic implementation. Full implementation will be added
    when git_operations module is complete.

    Args:
        repo_path: Path to the git repository

    Returns:
        RepositoryInfo with basic details
    """
    # For now, return basic info
    # Will be enhanced with git command execution in git_operations module
    return RepositoryInfo(
        path=repo_path,
        current_branch=None,  # Will be determined by git commands
        has_uncommitted_changes=False,  # Will be determined by git commands
        remote_urls=[],  # Will be determined by git commands
        is_detached=False,  # Will be determined by git commands
    )
