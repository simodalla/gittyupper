"""
Unit tests for git operations module.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from gittyupper.exceptions import GitCommandError, GitTimeoutError
from gittyupper.models import GitOptions, PullStatus, RepositoryInfo
from gittyupper import git_operations


class TestExecuteGitCommand:
    """Tests for execute_git_command function."""

    @patch("subprocess.run")
    def test_execute_successful_command(self, mock_run, temp_dir):
        """Test executing a successful git command."""
        mock_run.return_value = Mock(stdout="test output", stderr="", returncode=0, check=False)

        stdout, stderr, returncode = git_operations.execute_git_command(temp_dir, ["status"])

        assert stdout == "test output"
        assert stderr == ""
        assert returncode == 0
        mock_run.assert_called_once()

    @patch("subprocess.run")
    def test_execute_command_with_error(self, mock_run, temp_dir):
        """Test executing a git command that fails."""
        mock_run.return_value = Mock(stdout="", stderr="error message", returncode=1, check=False)

        stdout, stderr, returncode = git_operations.execute_git_command(temp_dir, ["invalid"])

        assert returncode == 1
        assert stderr == "error message"

    @patch("subprocess.run")
    def test_execute_command_timeout(self, mock_run, temp_dir):
        """Test git command timeout."""
        import subprocess

        mock_run.side_effect = subprocess.TimeoutExpired("git", 5)

        with pytest.raises(GitTimeoutError):
            git_operations.execute_git_command(temp_dir, ["status"], timeout=5)

    @patch("subprocess.run")
    def test_execute_command_git_not_found(self, mock_run, temp_dir):
        """Test when git is not found."""
        mock_run.side_effect = FileNotFoundError("git not found")

        with pytest.raises(GitCommandError, match="Git command not found"):
            git_operations.execute_git_command(temp_dir, ["status"])


class TestGetCurrentBranch:
    """Tests for get_current_branch function."""

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_current_branch_success(self, mock_execute, temp_dir):
        """Test getting current branch successfully."""
        mock_execute.return_value = ("main\n", "", 0)

        branch = git_operations.get_current_branch(temp_dir)

        assert branch == "main"
        mock_execute.assert_called_once()

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_current_branch_detached_head(self, mock_execute, temp_dir):
        """Test getting branch when HEAD is detached."""
        mock_execute.return_value = ("", "fatal: ref HEAD is not a symbolic ref", 128)

        branch = git_operations.get_current_branch(temp_dir)

        assert branch is None

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_current_branch_error(self, mock_execute, temp_dir):
        """Test handling error when getting branch."""
        mock_execute.side_effect = GitCommandError("test error", temp_dir, 1)

        branch = git_operations.get_current_branch(temp_dir)

        assert branch is None


class TestHasUncommittedChanges:
    """Tests for has_uncommitted_changes function."""

    @patch("gittyupper.git_operations.execute_git_command")
    def test_has_uncommitted_changes_true(self, mock_execute, temp_dir):
        """Test detecting uncommitted changes."""
        mock_execute.return_value = (" M file.txt\n", "", 0)

        result = git_operations.has_uncommitted_changes(temp_dir)

        assert result is True

    @patch("gittyupper.git_operations.execute_git_command")
    def test_has_uncommitted_changes_false(self, mock_execute, temp_dir):
        """Test detecting clean working directory."""
        mock_execute.return_value = ("", "", 0)

        result = git_operations.has_uncommitted_changes(temp_dir)

        assert result is False

    @patch("gittyupper.git_operations.execute_git_command")
    def test_has_uncommitted_changes_error(self, mock_execute, temp_dir):
        """Test handling error when checking for changes."""
        mock_execute.side_effect = GitCommandError("test error", temp_dir, 1)

        result = git_operations.has_uncommitted_changes(temp_dir)

        assert result is False


class TestGetRemoteUrls:
    """Tests for get_remote_urls function."""

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_remote_urls_success(self, mock_execute, temp_dir):
        """Test getting remote URLs successfully."""
        mock_execute.return_value = (
            "origin\thttps://github.com/user/repo.git (fetch)\n"
            "origin\thttps://github.com/user/repo.git (push)\n",
            "",
            0,
        )

        urls = git_operations.get_remote_urls(temp_dir)

        assert len(urls) == 1
        assert urls[0] == "https://github.com/user/repo.git"

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_remote_urls_multiple_remotes(self, mock_execute, temp_dir):
        """Test getting multiple remote URLs."""
        mock_execute.return_value = (
            "origin\thttps://github.com/user/repo.git (fetch)\n"
            "upstream\thttps://github.com/original/repo.git (fetch)\n",
            "",
            0,
        )

        urls = git_operations.get_remote_urls(temp_dir)

        assert len(urls) == 2
        assert "https://github.com/user/repo.git" in urls
        assert "https://github.com/original/repo.git" in urls

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_remote_urls_no_remotes(self, mock_execute, temp_dir):
        """Test getting remote URLs when none configured."""
        mock_execute.return_value = ("", "", 0)

        urls = git_operations.get_remote_urls(temp_dir)

        assert len(urls) == 0

    @patch("gittyupper.git_operations.execute_git_command")
    def test_get_remote_urls_error(self, mock_execute, temp_dir):
        """Test handling error when getting remote URLs."""
        mock_execute.side_effect = GitCommandError("test error", temp_dir, 1)

        urls = git_operations.get_remote_urls(temp_dir)

        assert len(urls) == 0


class TestParsePullOutput:
    """Tests for parse_pull_output function."""

    def test_parse_already_updated(self):
        """Test parsing 'already up to date' output."""
        status = git_operations.parse_pull_output("Already up to date.", "", 0)
        assert status == PullStatus.ALREADY_UPDATED

    def test_parse_fast_forward(self):
        """Test parsing fast-forward output."""
        stdout = "Updating abc123..def456\nFast-forward\n 1 file changed"
        status = git_operations.parse_pull_output(stdout, "", 0)
        assert status == PullStatus.FAST_FORWARD

    def test_parse_conflict(self):
        """Test parsing merge conflict output."""
        stderr = "CONFLICT (content): Merge conflict in file.txt\n"
        status = git_operations.parse_pull_output("", stderr, 1)
        assert status == PullStatus.CONFLICT

    def test_parse_uncommitted_changes(self):
        """Test parsing uncommitted changes error."""
        stderr = "error: Your local changes would be overwritten by merge"
        status = git_operations.parse_pull_output("", stderr, 1)
        assert status == PullStatus.UNCOMMITTED_CHANGES

    def test_parse_auth_failed(self):
        """Test parsing authentication failure."""
        stderr = "fatal: Authentication failed for 'https://github.com/user/repo.git'"
        status = git_operations.parse_pull_output("", stderr, 128)
        assert status == PullStatus.AUTH_FAILED

    def test_parse_no_remote(self):
        """Test parsing no remote error."""
        stderr = "fatal: No remote repository specified."
        status = git_operations.parse_pull_output("", stderr, 128)
        assert status == PullStatus.NO_REMOTE

    def test_parse_generic_error(self):
        """Test parsing generic error."""
        status = git_operations.parse_pull_output("", "fatal: unknown error", 1)
        assert status == PullStatus.ERROR

    def test_parse_success(self):
        """Test parsing successful pull."""
        stdout = "From https://github.com/user/repo\n * branch main -> FETCH_HEAD"
        status = git_operations.parse_pull_output(stdout, "", 0)
        assert status == PullStatus.SUCCESS


class TestPullRepository:
    """Tests for pull_repository function."""

    def test_pull_with_uncommitted_changes(self, temp_dir):
        """Test pull when repository has uncommitted changes."""
        repo = RepositoryInfo(path=temp_dir)
        options = GitOptions()

        with patch("gittyupper.git_operations.has_uncommitted_changes", return_value=True):
            result = git_operations.pull_repository(repo, options)

        assert result.status == PullStatus.UNCOMMITTED_CHANGES
        assert "uncommitted changes" in result.message.lower()

    def test_pull_with_no_remote(self, temp_dir):
        """Test pull when no remote is configured."""
        repo = RepositoryInfo(path=temp_dir)
        options = GitOptions()

        with patch("gittyupper.git_operations.has_uncommitted_changes", return_value=False):
            with patch("gittyupper.git_operations.get_remote_urls", return_value=[]):
                result = git_operations.pull_repository(repo, options)

        assert result.status == PullStatus.NO_REMOTE
        assert "no remote" in result.message.lower()

    def test_pull_dry_run(self, temp_dir):
        """Test pull in dry-run mode."""
        repo = RepositoryInfo(path=temp_dir)
        options = GitOptions(dry_run=True)

        with patch("gittyupper.git_operations.has_uncommitted_changes", return_value=False):
            with patch(
                "gittyupper.git_operations.get_remote_urls",
                return_value=["https://github.com/user/repo.git"],
            ):
                result = git_operations.pull_repository(repo, options)

        assert result.status == PullStatus.SUCCESS
        assert "dry run" in result.message.lower()

    @patch("gittyupper.git_operations.execute_git_command")
    def test_pull_successful(self, mock_execute, temp_dir):
        """Test successful pull operation."""
        repo = RepositoryInfo(path=temp_dir)
        options = GitOptions()

        mock_execute.return_value = ("Already up to date.", "", 0)

        with patch("gittyupper.git_operations.has_uncommitted_changes", return_value=False):
            with patch(
                "gittyupper.git_operations.get_remote_urls",
                return_value=["https://github.com/user/repo.git"],
            ):
                result = git_operations.pull_repository(repo, options)

        assert result.status == PullStatus.ALREADY_UPDATED
        assert result.duration >= 0

    @patch("gittyupper.git_operations.execute_git_command")
    def test_pull_with_file_changes(self, mock_execute, temp_dir):
        """Test pull that updates files."""
        repo = RepositoryInfo(path=temp_dir)
        options = GitOptions()

        stdout = "Fast-forward\n 3 files changed, 45 insertions(+), 12 deletions(-)"
        mock_execute.return_value = (stdout, "", 0)

        with patch("gittyupper.git_operations.has_uncommitted_changes", return_value=False):
            with patch(
                "gittyupper.git_operations.get_remote_urls",
                return_value=["https://github.com/user/repo.git"],
            ):
                result = git_operations.pull_repository(repo, options)

        assert result.status == PullStatus.FAST_FORWARD
        assert result.files_changed == 3
        assert result.insertions == 45
        assert result.deletions == 12

    @patch("gittyupper.git_operations.execute_git_command")
    def test_pull_timeout(self, mock_execute, temp_dir):
        """Test pull operation timeout."""
        repo = RepositoryInfo(path=temp_dir)
        options = GitOptions(timeout=5)

        mock_execute.side_effect = GitTimeoutError("Timeout", temp_dir, -1)

        with patch("gittyupper.git_operations.has_uncommitted_changes", return_value=False):
            with patch(
                "gittyupper.git_operations.get_remote_urls",
                return_value=["https://github.com/user/repo.git"],
            ):
                result = git_operations.pull_repository(repo, options)

        assert result.status == PullStatus.TIMEOUT
        assert "timed out" in result.message.lower()


class TestEnrichRepositoryInfo:
    """Tests for enrich_repository_info function."""

    @patch("gittyupper.git_operations.get_current_branch")
    @patch("gittyupper.git_operations.has_uncommitted_changes")
    @patch("gittyupper.git_operations.get_remote_urls")
    def test_enrich_repository_info(self, mock_remotes, mock_changes, mock_branch, temp_dir):
        """Test enriching repository info with git details."""
        mock_branch.return_value = "main"
        mock_changes.return_value = False
        mock_remotes.return_value = ["https://github.com/user/repo.git"]

        repo = git_operations.enrich_repository_info(temp_dir)

        assert repo.path == temp_dir
        assert repo.current_branch == "main"
        assert repo.has_uncommitted_changes is False
        assert len(repo.remote_urls) == 1
        assert repo.is_detached is False

    @patch("gittyupper.git_operations.get_current_branch")
    @patch("gittyupper.git_operations.has_uncommitted_changes")
    @patch("gittyupper.git_operations.get_remote_urls")
    def test_enrich_repository_info_detached(
        self, mock_remotes, mock_changes, mock_branch, temp_dir
    ):
        """Test enriching repository info with detached HEAD."""
        mock_branch.return_value = None
        mock_changes.return_value = True
        mock_remotes.return_value = []

        repo = git_operations.enrich_repository_info(temp_dir)

        assert repo.current_branch is None
        assert repo.has_uncommitted_changes is True
        assert repo.remote_urls == []
        assert repo.is_detached is True
