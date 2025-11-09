"""
Git command execution and operations.

This module handles executing git commands and parsing their output.
Both sync and async versions are provided.
"""

import asyncio
import subprocess
from pathlib import Path

from gittyupper.exceptions import GitCommandError, GitTimeoutError
from gittyupper.models import GitOptions, PullResult, PullStatus, RepositoryInfo


def execute_git_command(
    repo_path: Path, command: list[str], timeout: int = 30
) -> tuple[str, str, int]:
    """
    Execute a git command in a repository.

    Args:
        repo_path: Path to the repository
        command: Git command and arguments (e.g., ['status', '--porcelain'])
        timeout: Command timeout in seconds

    Returns:
        Tuple of (stdout, stderr, returncode)

    Raises:
        GitTimeoutError: If command times out
        GitCommandError: If command fails
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), *command],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,  # Don't raise on non-zero return code
        )
        return result.stdout, result.stderr, result.returncode

    except subprocess.TimeoutExpired as e:
        raise GitTimeoutError(f"Git command timed out after {timeout}s", repo_path, -1) from e
    except FileNotFoundError as e:
        raise GitCommandError("Git command not found", repo_path, -1) from e
    except Exception as e:
        raise GitCommandError(str(e), repo_path, -1) from e


def get_current_branch(repo_path: Path) -> str | None:
    """
    Get the current branch name.

    Args:
        repo_path: Path to the repository

    Returns:
        Branch name or None if detached HEAD
    """
    try:
        stdout, _stderr, returncode = execute_git_command(
            repo_path, ["symbolic-ref", "--short", "HEAD"], timeout=5
        )
        if returncode == 0:
            return stdout.strip()
        return None
    except (GitCommandError, GitTimeoutError):
        return None


def has_uncommitted_changes(repo_path: Path) -> bool:
    """
    Check for uncommitted changes.

    Args:
        repo_path: Path to the repository

    Returns:
        True if there are uncommitted changes
    """
    try:
        stdout, _stderr, returncode = execute_git_command(
            repo_path, ["status", "--porcelain"], timeout=5
        )
        if returncode == 0:
            return bool(stdout.strip())
        return False
    except (GitCommandError, GitTimeoutError):
        return False


def get_remote_urls(repo_path: Path) -> list[str]:
    """
    Get list of remote URLs.

    Args:
        repo_path: Path to the repository

    Returns:
        List of remote URLs
    """
    try:
        stdout, _stderr, returncode = execute_git_command(repo_path, ["remote", "-v"], timeout=5)
        if returncode == 0:
            urls = []
            for line in stdout.strip().split("\n"):
                if line and "(fetch)" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        urls.append(parts[1])
            return urls
        return []
    except (GitCommandError, GitTimeoutError):
        return []


def parse_pull_output(stdout: str, stderr: str, returncode: int) -> PullStatus:
    """
    Parse git pull output to determine status.

    Args:
        stdout: Standard output from git pull
        stderr: Standard error from git pull
        returncode: Return code from git pull

    Returns:
        PullStatus enum value
    """
    combined = stdout + " " + stderr

    # Check for various status patterns
    if returncode == 0:
        if "Already up to date" in combined or "Already up-to-date" in combined:
            return PullStatus.ALREADY_UPDATED
        if "Fast-forward" in combined:
            return PullStatus.FAST_FORWARD
        return PullStatus.SUCCESS

    # Error conditions
    if "CONFLICT" in combined or "Automatic merge failed" in combined:
        return PullStatus.CONFLICT

    if any(
        phrase in combined
        for phrase in [
            "Please commit your changes",
            "Your local changes would be overwritten",
            "would be overwritten by merge",
        ]
    ):
        return PullStatus.UNCOMMITTED_CHANGES

    if any(
        phrase in combined
        for phrase in [
            "Authentication failed",
            "Permission denied",
            "Could not read from remote",
            "fatal: Could not read",
        ]
    ):
        return PullStatus.AUTH_FAILED

    if "No remote" in combined or "does not appear to be a git repository" in combined:
        return PullStatus.NO_REMOTE

    return PullStatus.ERROR


def pull_repository(repo: RepositoryInfo, options: GitOptions) -> PullResult:
    """
    Execute git pull on a repository (synchronous version).

    Args:
        repo: Repository information
        options: Git operation options

    Returns:
        PullResult with operation details
    """
    import time

    start_time = time.time()

    # Check for uncommitted changes first
    if has_uncommitted_changes(repo.path):
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.UNCOMMITTED_CHANGES,
            message="Repository has uncommitted changes",
            duration=duration,
        )

    # Check if there's a remote configured
    remotes = get_remote_urls(repo.path)
    if not remotes:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.NO_REMOTE,
            message="No remote repository configured",
            duration=duration,
        )

    # Perform dry run if requested
    if options.dry_run:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.SUCCESS,
            message="Dry run - would execute: git pull " + " ".join(options.pull_args),
            duration=duration,
        )

    # Execute git pull
    try:
        stdout, stderr, returncode = execute_git_command(
            repo.path, ["pull", *options.pull_args], timeout=options.timeout
        )

        duration = time.time() - start_time
        status = parse_pull_output(stdout, stderr, returncode)

        # Parse file changes if available
        files_changed = None
        insertions = None
        deletions = None

        # Look for patterns like: "3 files changed, 45 insertions(+), 12 deletions(-)"
        for line in stdout.split("\n"):
            if "file" in line and "changed" in line:
                parts = line.split()
                try:
                    files_changed = int(parts[0])
                    for i, part in enumerate(parts):
                        if "insertion" in part and i > 0:
                            insertions = int(parts[i - 1])
                        if "deletion" in part and i > 0:
                            deletions = int(parts[i - 1])
                except (ValueError, IndexError):
                    pass

        message = stdout.strip() if stdout.strip() else stderr.strip()
        if not message:
            message = "Pull completed"

        return PullResult(
            repo=repo,
            status=status,
            message=message,
            files_changed=files_changed,
            insertions=insertions,
            deletions=deletions,
            duration=duration,
            error_detail=stderr if stderr.strip() else None,
        )

    except GitTimeoutError as e:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.TIMEOUT,
            message=f"Pull operation timed out after {options.timeout}s",
            duration=duration,
            error_detail=str(e),
        )

    except GitCommandError as e:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.ERROR,
            message=f"Git command failed: {e}",
            duration=duration,
            error_detail=str(e),
        )


def enrich_repository_info(repo_path: Path) -> RepositoryInfo:
    """
    Create RepositoryInfo with full details from git commands.

    Args:
        repo_path: Path to the repository

    Returns:
        RepositoryInfo with all available details
    """
    return RepositoryInfo(
        path=repo_path,
        current_branch=get_current_branch(repo_path),
        has_uncommitted_changes=has_uncommitted_changes(repo_path),
        remote_urls=get_remote_urls(repo_path),
        is_detached=get_current_branch(repo_path) is None,
    )


# ============================================================================
# ASYNC VERSIONS
# ============================================================================


async def execute_git_command_async(
    repo_path: Path, command: list[str], timeout: int = 30
) -> tuple[str, str, int]:
    """
    Execute a git command in a repository (async version).

    Args:
        repo_path: Path to the repository
        command: Git command and arguments (e.g., ['status', '--porcelain'])
        timeout: Command timeout in seconds

    Returns:
        Tuple of (stdout, stderr, returncode)

    Raises:
        GitTimeoutError: If command times out
        GitCommandError: If command fails
    """
    try:
        process = await asyncio.create_subprocess_exec(
            "git",
            "-C",
            str(repo_path),
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )
            stdout = stdout_bytes.decode("utf-8", errors="replace")
            stderr = stderr_bytes.decode("utf-8", errors="replace")
            returncode = process.returncode or 0

            return stdout, stderr, returncode

        except asyncio.TimeoutError as e:
            process.kill()
            await process.wait()
            raise GitTimeoutError(f"Git command timed out after {timeout}s", repo_path, -1) from e

    except FileNotFoundError as e:
        raise GitCommandError("Git command not found", repo_path, -1) from e
    except Exception as e:
        raise GitCommandError(str(e), repo_path, -1) from e


async def get_current_branch_async(repo_path: Path) -> str | None:
    """
    Get the current branch name (async version).

    Args:
        repo_path: Path to the repository

    Returns:
        Branch name or None if detached HEAD
    """
    try:
        stdout, _stderr, returncode = await execute_git_command_async(
            repo_path, ["symbolic-ref", "--short", "HEAD"], timeout=5
        )
        if returncode == 0:
            return stdout.strip()
        return None
    except (GitCommandError, GitTimeoutError):
        return None


async def has_uncommitted_changes_async(repo_path: Path) -> bool:
    """
    Check for uncommitted changes (async version).

    Args:
        repo_path: Path to the repository

    Returns:
        True if there are uncommitted changes
    """
    try:
        stdout, _stderr, returncode = await execute_git_command_async(
            repo_path, ["status", "--porcelain"], timeout=5
        )
        if returncode == 0:
            return bool(stdout.strip())
        return False
    except (GitCommandError, GitTimeoutError):
        return False


async def get_remote_urls_async(repo_path: Path) -> list[str]:
    """
    Get list of remote URLs (async version).

    Args:
        repo_path: Path to the repository

    Returns:
        List of remote URLs
    """
    try:
        stdout, _stderr, returncode = await execute_git_command_async(
            repo_path, ["remote", "-v"], timeout=5
        )
        if returncode == 0:
            urls = []
            for line in stdout.strip().split("\n"):
                if line and "(fetch)" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        urls.append(parts[1])
            return urls
        return []
    except (GitCommandError, GitTimeoutError):
        return []


async def pull_repository_async(repo: RepositoryInfo, options: GitOptions) -> PullResult:
    """
    Execute git pull on a repository (async version).

    Args:
        repo: Repository information
        options: Git operation options

    Returns:
        PullResult with operation details
    """
    import time

    start_time = time.time()

    # Check for uncommitted changes first
    if await has_uncommitted_changes_async(repo.path):
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.UNCOMMITTED_CHANGES,
            message="Repository has uncommitted changes",
            duration=duration,
        )

    # Check if there's a remote configured
    remotes = await get_remote_urls_async(repo.path)
    if not remotes:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.NO_REMOTE,
            message="No remote repository configured",
            duration=duration,
        )

    # Perform dry run if requested
    if options.dry_run:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.SUCCESS,
            message="Dry run - would execute: git pull " + " ".join(options.pull_args),
            duration=duration,
        )

    # Execute git pull
    try:
        stdout, stderr, returncode = await execute_git_command_async(
            repo.path, ["pull", *options.pull_args], timeout=options.timeout
        )

        duration = time.time() - start_time
        status = parse_pull_output(stdout, stderr, returncode)

        # Parse file changes if available
        files_changed = None
        insertions = None
        deletions = None

        # Look for patterns like: "3 files changed, 45 insertions(+), 12 deletions(-)"
        for line in stdout.split("\n"):
            if "file" in line and "changed" in line:
                parts = line.split()
                try:
                    files_changed = int(parts[0])
                    for i, part in enumerate(parts):
                        if "insertion" in part and i > 0:
                            insertions = int(parts[i - 1])
                        if "deletion" in part and i > 0:
                            deletions = int(parts[i - 1])
                except (ValueError, IndexError):
                    pass

        message = stdout.strip() if stdout.strip() else stderr.strip()
        if not message:
            message = "Pull completed"

        return PullResult(
            repo=repo,
            status=status,
            message=message,
            files_changed=files_changed,
            insertions=insertions,
            deletions=deletions,
            duration=duration,
            error_detail=stderr if stderr.strip() else None,
        )

    except GitTimeoutError as e:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.TIMEOUT,
            message=f"Pull operation timed out after {options.timeout}s",
            duration=duration,
            error_detail=str(e),
        )

    except GitCommandError as e:
        duration = time.time() - start_time
        return PullResult(
            repo=repo,
            status=PullStatus.ERROR,
            message=f"Git command failed: {e}",
            duration=duration,
            error_detail=str(e),
        )


async def enrich_repository_info_async(repo_path: Path) -> RepositoryInfo:
    """
    Create RepositoryInfo with full details from git commands (async version).

    Args:
        repo_path: Path to the repository

    Returns:
        RepositoryInfo with all available details
    """
    branch = await get_current_branch_async(repo_path)
    return RepositoryInfo(
        path=repo_path,
        current_branch=branch,
        has_uncommitted_changes=await has_uncommitted_changes_async(repo_path),
        remote_urls=await get_remote_urls_async(repo_path),
        is_detached=branch is None,
    )


async def pull_repositories_concurrent(
    repos: list[RepositoryInfo], options: GitOptions, concurrency: int = 4
) -> list[PullResult]:
    """
    Pull multiple repositories concurrently with rate limiting.

    Args:
        repos: List of repositories to pull
        options: Git operation options
        concurrency: Maximum number of concurrent operations

    Returns:
        List of pull results
    """
    semaphore = asyncio.Semaphore(concurrency)

    async def pull_with_semaphore(repo: RepositoryInfo) -> PullResult:
        async with semaphore:
            return await pull_repository_async(repo, options)

    tasks = [pull_with_semaphore(repo) for repo in repos]
    return await asyncio.gather(*tasks, return_exceptions=False)
