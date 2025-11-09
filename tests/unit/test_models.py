"""
Unit tests for data models.
"""

from gittyupper.models import (
    DEFAULT_CONCURRENCY,
    DEFAULT_EXCLUSIONS,
    DEFAULT_TIMEOUT,
    Configuration,
    GitOptions,
    OutputFormat,
    OutputOptions,
    PullResult,
    PullStatus,
    RepositoryInfo,
    ScanOptions,
    ScanResult,
)


class TestPullStatus:
    """Tests for PullStatus enum."""

    def test_all_statuses_exist(self):
        """Test that all expected statuses are defined."""
        expected_statuses = [
            "SUCCESS",
            "ALREADY_UPDATED",
            "FAST_FORWARD",
            "CONFLICT",
            "ERROR",
            "UNCOMMITTED_CHANGES",
            "NO_REMOTE",
            "AUTH_FAILED",
            "TIMEOUT",
            "SKIPPED",
        ]
        for status_name in expected_statuses:
            assert hasattr(PullStatus, status_name)


class TestOutputFormat:
    """Tests for OutputFormat enum."""

    def test_all_formats_exist(self):
        """Test that all expected formats are defined."""
        expected_formats = ["TREE", "FLAT", "JSON"]
        for format_name in expected_formats:
            assert hasattr(OutputFormat, format_name)


class TestRepositoryInfo:
    """Tests for RepositoryInfo dataclass."""

    def test_create_minimal_repo_info(self, temp_dir):
        """Test creating repository info with minimal data."""
        repo = RepositoryInfo(path=temp_dir)
        assert repo.path == temp_dir
        assert repo.current_branch is None
        assert repo.has_uncommitted_changes is False
        assert repo.remote_urls == []
        assert repo.is_detached is False

    def test_create_full_repo_info(self, temp_dir):
        """Test creating repository info with all fields."""
        repo = RepositoryInfo(
            path=temp_dir,
            current_branch="main",
            has_uncommitted_changes=True,
            remote_urls=["https://github.com/user/repo.git"],
            is_detached=False,
        )
        assert repo.path == temp_dir
        assert repo.current_branch == "main"
        assert repo.has_uncommitted_changes is True
        assert len(repo.remote_urls) == 1
        assert repo.is_detached is False

    def test_str_representation_with_branch(self, temp_dir):
        """Test string representation with branch."""
        repo = RepositoryInfo(path=temp_dir, current_branch="main")
        str_repr = str(repo)
        assert str(temp_dir) in str_repr
        assert "[main]" in str_repr

    def test_str_representation_detached(self, temp_dir):
        """Test string representation with detached HEAD."""
        repo = RepositoryInfo(path=temp_dir, is_detached=True)
        str_repr = str(repo)
        assert str(temp_dir) in str_repr
        assert "[detached]" in str_repr


class TestPullResult:
    """Tests for PullResult dataclass."""

    def test_create_minimal_pull_result(self, temp_dir):
        """Test creating pull result with minimal data."""
        repo = RepositoryInfo(path=temp_dir)
        result = PullResult(repo=repo, status=PullStatus.SUCCESS, message="Updated successfully")
        assert result.repo == repo
        assert result.status == PullStatus.SUCCESS
        assert result.message == "Updated successfully"
        assert result.files_changed is None
        assert result.duration == 0.0

    def test_create_full_pull_result(self, temp_dir):
        """Test creating pull result with all fields."""
        repo = RepositoryInfo(path=temp_dir)
        result = PullResult(
            repo=repo,
            status=PullStatus.FAST_FORWARD,
            message="Fast-forward",
            files_changed=5,
            insertions=100,
            deletions=50,
            duration=2.5,
        )
        assert result.files_changed == 5
        assert result.insertions == 100
        assert result.deletions == 50
        assert result.duration == 2.5

    def test_is_success_property(self, temp_dir):
        """Test is_success property for successful statuses."""
        repo = RepositoryInfo(path=temp_dir)

        success_statuses = [
            PullStatus.SUCCESS,
            PullStatus.ALREADY_UPDATED,
            PullStatus.FAST_FORWARD,
        ]
        for status in success_statuses:
            result = PullResult(repo=repo, status=status, message="test")
            assert result.is_success is True

        error_statuses = [PullStatus.ERROR, PullStatus.CONFLICT]
        for status in error_statuses:
            result = PullResult(repo=repo, status=status, message="test")
            assert result.is_success is False

    def test_is_error_property(self, temp_dir):
        """Test is_error property for error statuses."""
        repo = RepositoryInfo(path=temp_dir)

        error_statuses = [
            PullStatus.ERROR,
            PullStatus.CONFLICT,
            PullStatus.AUTH_FAILED,
            PullStatus.TIMEOUT,
        ]
        for status in error_statuses:
            result = PullResult(repo=repo, status=status, message="test")
            assert result.is_error is True

        success_statuses = [PullStatus.SUCCESS, PullStatus.ALREADY_UPDATED]
        for status in success_statuses:
            result = PullResult(repo=repo, status=status, message="test")
            assert result.is_error is False

    def test_is_skipped_property(self, temp_dir):
        """Test is_skipped property for skipped statuses."""
        repo = RepositoryInfo(path=temp_dir)

        skipped_statuses = [
            PullStatus.UNCOMMITTED_CHANGES,
            PullStatus.NO_REMOTE,
            PullStatus.SKIPPED,
        ]
        for status in skipped_statuses:
            result = PullResult(repo=repo, status=status, message="test")
            assert result.is_skipped is True

        non_skipped_statuses = [PullStatus.SUCCESS, PullStatus.ERROR]
        for status in non_skipped_statuses:
            result = PullResult(repo=repo, status=status, message="test")
            assert result.is_skipped is False


class TestScanResult:
    """Tests for ScanResult dataclass."""

    def test_create_empty_scan_result(self):
        """Test creating an empty scan result."""
        result = ScanResult(repositories=[], pull_results=[], total_time=1.5)
        assert result.total_repos == 0
        assert result.successful_pulls == 0
        assert result.failed_pulls == 0
        assert result.skipped_pulls == 0
        assert result.total_time == 1.5

    def test_scan_result_properties(self, temp_dir):
        """Test scan result computed properties."""
        repo1 = RepositoryInfo(path=temp_dir / "repo1")
        repo2 = RepositoryInfo(path=temp_dir / "repo2")
        repo3 = RepositoryInfo(path=temp_dir / "repo3")

        results = [
            PullResult(repo=repo1, status=PullStatus.SUCCESS, message="OK"),
            PullResult(repo=repo2, status=PullStatus.ERROR, message="Failed"),
            PullResult(repo=repo3, status=PullStatus.UNCOMMITTED_CHANGES, message="Skipped"),
        ]

        scan_result = ScanResult(
            repositories=[repo1, repo2, repo3], pull_results=results, total_time=5.0
        )

        assert scan_result.total_repos == 3
        assert scan_result.successful_pulls == 1
        assert scan_result.failed_pulls == 1
        assert scan_result.skipped_pulls == 1


class TestScanOptions:
    """Tests for ScanOptions dataclass."""

    def test_create_default_scan_options(self):
        """Test creating scan options with defaults."""
        options = ScanOptions()
        assert options.max_depth is None
        assert options.exclusions == []
        assert options.inclusions == []
        assert options.follow_symlinks is False

    def test_create_custom_scan_options(self):
        """Test creating scan options with custom values."""
        options = ScanOptions(
            max_depth=5,
            exclusions=["node_modules", "venv"],
            inclusions=["*.py"],
            follow_symlinks=True,
        )
        assert options.max_depth == 5
        assert len(options.exclusions) == 2
        assert options.follow_symlinks is True


class TestGitOptions:
    """Tests for GitOptions dataclass."""

    def test_create_default_git_options(self):
        """Test creating git options with defaults."""
        options = GitOptions()
        assert options.timeout == 30
        assert options.pull_args == ["--all"]
        assert options.dry_run is False

    def test_create_custom_git_options(self):
        """Test creating git options with custom values."""
        options = GitOptions(timeout=60, pull_args=["--rebase", "--autostash"], dry_run=True)
        assert options.timeout == 60
        assert options.pull_args == ["--rebase", "--autostash"]
        assert options.dry_run is True


class TestOutputOptions:
    """Tests for OutputOptions dataclass."""

    def test_create_default_output_options(self):
        """Test creating output options with defaults."""
        options = OutputOptions()
        assert options.color is True
        assert options.verbose is False
        assert options.quiet is False
        assert options.format == OutputFormat.TREE
        assert options.show_progress is True

    def test_create_custom_output_options(self):
        """Test creating output options with custom values."""
        options = OutputOptions(color=False, verbose=True, quiet=False, format=OutputFormat.JSON)
        assert options.color is False
        assert options.verbose is True
        assert options.format == OutputFormat.JSON


class TestConfiguration:
    """Tests for Configuration dataclass."""

    def test_create_default_configuration(self):
        """Test creating configuration with defaults."""
        config = Configuration()
        assert isinstance(config.scan_options, ScanOptions)
        assert isinstance(config.git_options, GitOptions)
        assert isinstance(config.output_options, OutputOptions)
        assert config.concurrency == 4

    def test_create_custom_configuration(self):
        """Test creating configuration with custom values."""
        scan_opts = ScanOptions(max_depth=10)
        git_opts = GitOptions(timeout=60)
        output_opts = OutputOptions(color=False)

        config = Configuration(
            scan_options=scan_opts,
            git_options=git_opts,
            output_options=output_opts,
            concurrency=8,
        )
        assert config.scan_options.max_depth == 10
        assert config.git_options.timeout == 60
        assert config.output_options.color is False
        assert config.concurrency == 8


class TestConstants:
    """Tests for module constants."""

    def test_default_exclusions_defined(self):
        """Test that default exclusions are defined."""
        assert isinstance(DEFAULT_EXCLUSIONS, list)
        assert len(DEFAULT_EXCLUSIONS) > 0
        assert "node_modules" in DEFAULT_EXCLUSIONS
        assert ".venv" in DEFAULT_EXCLUSIONS

    def test_default_timeout_defined(self):
        """Test that default timeout is defined."""
        assert DEFAULT_TIMEOUT == 30

    def test_default_concurrency_defined(self):
        """Test that default concurrency is defined."""
        assert DEFAULT_CONCURRENCY == 4
