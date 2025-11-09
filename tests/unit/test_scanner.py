"""
Unit tests for scanner module.
"""

import pytest
from pathlib import Path

from gittyupper.exceptions import InvalidPathError
from gittyupper.models import ScanOptions
from gittyupper.scanner import (
    is_git_repository,
    matches_inclusion,
    scan_directory,
    should_skip_directory,
)


class TestIsGitRepository:
    """Tests for is_git_repository function."""

    def test_is_git_repository_true(self, temp_dir):
        """Test detecting a valid git repository."""
        repo = temp_dir / "test_repo"
        repo.mkdir()
        (repo / ".git").mkdir()
        assert is_git_repository(repo) is True

    def test_is_git_repository_false_no_git_dir(self, temp_dir):
        """Test detecting non-repository (no .git directory)."""
        non_repo = temp_dir / "not_a_repo"
        non_repo.mkdir()
        assert is_git_repository(non_repo) is False

    def test_is_git_repository_false_git_is_file(self, temp_dir):
        """Test detecting non-repository (.git is a file, not directory)."""
        fake_repo = temp_dir / "fake_repo"
        fake_repo.mkdir()
        (fake_repo / ".git").touch()  # Create file, not directory
        assert is_git_repository(fake_repo) is False


class TestShouldSkipDirectory:
    """Tests for should_skip_directory function."""

    def test_skip_default_exclusion(self, temp_dir):
        """Test skipping directories in DEFAULT_EXCLUSIONS."""
        node_modules = temp_dir / "node_modules"
        node_modules.mkdir()
        assert should_skip_directory(node_modules, []) is True

        venv = temp_dir / ".venv"
        venv.mkdir()
        assert should_skip_directory(venv, []) is True

    def test_skip_custom_exclusion(self, temp_dir):
        """Test skipping directories matching custom patterns."""
        custom_dir = temp_dir / "custom_exclude"
        custom_dir.mkdir()
        assert should_skip_directory(custom_dir, ["custom_*"]) is True

    def test_no_skip_regular_directory(self, temp_dir):
        """Test not skipping regular directories."""
        regular_dir = temp_dir / "my_project"
        regular_dir.mkdir()
        assert should_skip_directory(regular_dir, []) is False

    def test_skip_with_wildcard_pattern(self, temp_dir):
        """Test skipping with wildcard patterns."""
        test_dir = temp_dir / "test_output"
        test_dir.mkdir()
        assert should_skip_directory(test_dir, ["*_output"]) is True

    def test_skip_with_full_path_pattern(self, temp_dir):
        """Test skipping with full path patterns."""
        subdir = temp_dir / "projects" / "archived"
        subdir.mkdir(parents=True)
        assert should_skip_directory(subdir, ["projects/archived"], temp_dir) is True


class TestMatchesInclusion:
    """Tests for matches_inclusion function."""

    def test_matches_inclusion_no_patterns(self, temp_dir):
        """Test that everything matches when no inclusion patterns specified."""
        any_dir = temp_dir / "any_directory"
        any_dir.mkdir()
        assert matches_inclusion(any_dir, []) is True

    def test_matches_inclusion_exact_match(self, temp_dir):
        """Test exact name match."""
        python_dir = temp_dir / "python_project"
        python_dir.mkdir()
        assert matches_inclusion(python_dir, ["python_project"]) is True
        assert matches_inclusion(python_dir, ["rust_project"]) is False

    def test_matches_inclusion_wildcard(self, temp_dir):
        """Test wildcard matching."""
        python_dir = temp_dir / "python_project"
        python_dir.mkdir()
        assert matches_inclusion(python_dir, ["python_*"]) is True
        assert matches_inclusion(python_dir, ["*_project"]) is True
        assert matches_inclusion(python_dir, ["rust_*"]) is False


class TestScanDirectory:
    """Tests for scan_directory function."""

    def test_scan_invalid_path(self, temp_dir):
        """Test scanning non-existent path raises error."""
        invalid_path = temp_dir / "does_not_exist"
        options = ScanOptions()
        with pytest.raises(InvalidPathError):
            scan_directory(invalid_path, options)

    def test_scan_file_not_directory(self, temp_dir):
        """Test scanning a file (not directory) raises error."""
        file_path = temp_dir / "file.txt"
        file_path.touch()
        options = ScanOptions()
        with pytest.raises(InvalidPathError):
            scan_directory(file_path, options)

    def test_scan_single_repository(self, temp_dir):
        """Test scanning finds a single repository."""
        repo = temp_dir / "repo1"
        repo.mkdir()
        (repo / ".git").mkdir()

        options = ScanOptions()
        result = scan_directory(temp_dir, options)

        assert len(result) == 1
        assert result[0].path == repo

    def test_scan_multiple_repositories(self, temp_repo_structure):
        """Test scanning finds multiple repositories."""
        options = ScanOptions()
        result = scan_directory(temp_repo_structure, options)

        assert len(result) == 3  # repo1, repo2, repo3
        repo_names = [r.path.name for r in result]
        assert "repo1" in repo_names
        assert "repo2" in repo_names
        assert "repo3" in repo_names

    def test_scan_respects_exclusions(self, temp_dir):
        """Test scanning respects exclusion patterns."""
        # Create repos
        repo1 = temp_dir / "include_this"
        repo1.mkdir()
        (repo1 / ".git").mkdir()

        repo2 = temp_dir / "exclude_this"
        repo2.mkdir()
        (repo2 / ".git").mkdir()

        options = ScanOptions(exclusions=["exclude_*"])
        result = scan_directory(temp_dir, options)

        assert len(result) == 1
        assert result[0].path == repo1

    def test_scan_respects_inclusions(self, temp_dir):
        """Test scanning respects inclusion patterns."""
        # Create repos
        repo1 = temp_dir / "python_project"
        repo1.mkdir()
        (repo1 / ".git").mkdir()

        repo2 = temp_dir / "rust_project"
        repo2.mkdir()
        (repo2 / ".git").mkdir()

        options = ScanOptions(inclusions=["python_*"])
        result = scan_directory(temp_dir, options)

        assert len(result) == 1
        assert result[0].path == repo1

    def test_scan_respects_depth_limit(self, temp_dir):
        """Test scanning respects max depth limit."""
        # Create nested structure
        repo1 = temp_dir / "repo1"
        repo1.mkdir()
        (repo1 / ".git").mkdir()

        deep_dir = temp_dir / "level1" / "level2" / "level3"
        deep_dir.mkdir(parents=True)
        deep_repo = deep_dir / "deep_repo"
        deep_repo.mkdir()
        (deep_repo / ".git").mkdir()

        # Scan with depth limit of 1
        options = ScanOptions(max_depth=1)
        result = scan_directory(temp_dir, options)

        # Should only find repo1, not deep_repo
        assert len(result) == 1
        assert result[0].path == repo1

    def test_scan_nested_repositories(self, temp_dir):
        """Test scanning with nested directory structure."""
        # Create nested repos
        projects = temp_dir / "projects"
        projects.mkdir()

        work = projects / "work"
        work.mkdir()
        repo1 = work / "repo1"
        repo1.mkdir()
        (repo1 / ".git").mkdir()

        personal = projects / "personal"
        personal.mkdir()
        repo2 = personal / "repo2"
        repo2.mkdir()
        (repo2 / ".git").mkdir()

        options = ScanOptions()
        result = scan_directory(temp_dir, options)

        assert len(result) == 2
        repo_names = [r.path.name for r in result]
        assert "repo1" in repo_names
        assert "repo2" in repo_names

    def test_scan_skips_node_modules(self, temp_dir):
        """Test that node_modules directories are skipped."""
        # Create repo inside node_modules
        node_modules = temp_dir / "node_modules"
        node_modules.mkdir()
        hidden_repo = node_modules / "some_package"
        hidden_repo.mkdir()
        (hidden_repo / ".git").mkdir()

        # Create normal repo
        normal_repo = temp_dir / "my_project"
        normal_repo.mkdir()
        (normal_repo / ".git").mkdir()

        options = ScanOptions()
        result = scan_directory(temp_dir, options)

        # Should only find normal_repo, not the one in node_modules
        assert len(result) == 1
        assert result[0].path == normal_repo

    def test_scan_does_not_recurse_into_repositories(self, temp_dir):
        """Test that scanning doesn't recurse into found repositories."""
        # Create repo with nested .git (should not happen in practice, but test it)
        repo = temp_dir / "repo"
        repo.mkdir()
        (repo / ".git").mkdir()

        subdir = repo / "subproject"
        subdir.mkdir()
        (subdir / ".git").mkdir()

        options = ScanOptions()
        result = scan_directory(temp_dir, options)

        # Should only find the top-level repo
        assert len(result) == 1
        assert result[0].path == repo

    def test_scan_empty_directory(self, temp_dir):
        """Test scanning empty directory returns no results."""
        options = ScanOptions()
        result = scan_directory(temp_dir, options)
        assert len(result) == 0

    def test_scan_directory_with_only_non_repos(self, temp_dir):
        """Test scanning directory with only non-repository directories."""
        (temp_dir / "dir1").mkdir()
        (temp_dir / "dir2").mkdir()
        (temp_dir / "dir3").mkdir()

        options = ScanOptions()
        result = scan_directory(temp_dir, options)
        assert len(result) == 0
