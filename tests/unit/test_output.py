"""
Unit tests for output module.
"""

import json
from pathlib import Path

from gittyupper import output
from gittyupper.models import PullResult, PullStatus, RepositoryInfo


def test_format_json_output_empty():
    """Test JSON formatting with no repositories."""
    result = output.format_json_output([], [], Path("/test"), 1.23)
    data = json.loads(result)

    assert data["version"] == "0.1.0"
    assert data["root_path"] == "/test"
    assert data["execution_time"] == 1.23
    assert data["summary"]["total_repositories"] == 0
    assert data["summary"]["success"] == 0
    assert data["summary"]["skipped"] == 0
    assert data["summary"]["failed"] == 0
    assert data["repositories"] == []


def test_format_json_output_with_results():
    """Test JSON formatting with results."""
    repo = RepositoryInfo(
        path=Path("/test/repo"),
        current_branch="main",
        has_uncommitted_changes=False,
        remote_urls=["https://github.com/user/repo.git"],
        is_detached=False,
    )

    result1 = PullResult(
        repo=repo,
        status=PullStatus.SUCCESS,
        message="Updated successfully",
        files_changed=3,
        insertions=10,
        deletions=5,
        duration=1.5,
    )

    result2 = PullResult(
        repo=repo,
        status=PullStatus.UNCOMMITTED_CHANGES,
        message="Skipped due to uncommitted changes",
        duration=0.1,
    )

    result3 = PullResult(
        repo=repo,
        status=PullStatus.ERROR,
        message="Pull failed",
        error_detail="Network timeout",
        duration=30.0,
    )

    results = [result1, result2, result3]
    json_output = output.format_json_output([repo] * 3, results, Path("/test"), 35.5)
    data = json.loads(json_output)

    assert data["version"] == "0.1.0"
    assert data["root_path"] == "/test"
    assert data["execution_time"] == 35.5
    assert data["summary"]["total_repositories"] == 3
    assert data["summary"]["success"] == 1
    assert data["summary"]["skipped"] == 1
    assert data["summary"]["failed"] == 1
    assert len(data["repositories"]) == 3


def test_format_json_output_structure():
    """Test JSON output structure."""
    repo = RepositoryInfo(
        path=Path("/test/repo"),
        current_branch="main",
        remote_urls=["git@github.com:user/repo.git"],
    )

    result = PullResult(
        repo=repo,
        status=PullStatus.FAST_FORWARD,
        message="Fast-forward",
        files_changed=2,
        duration=1.0,
    )

    json_output = output.format_json_output([repo], [result], Path("/test"), 1.5)
    data = json.loads(json_output)

    # Check top-level structure
    assert "version" in data
    assert "root_path" in data
    assert "execution_time" in data
    assert "summary" in data
    assert "repositories" in data

    # Check summary structure
    assert "total_repositories" in data["summary"]
    assert "success" in data["summary"]
    assert "skipped" in data["summary"]
    assert "failed" in data["summary"]

    # Check repository structure
    repo_data = data["repositories"][0]
    assert "repository" in repo_data
    assert "status" in repo_data
    assert "message" in repo_data
    assert "duration" in repo_data
    assert "is_success" in repo_data
    assert "is_error" in repo_data
    assert "is_skipped" in repo_data

    # Check repository info structure
    repo_info = repo_data["repository"]
    assert "path" in repo_info
    assert "current_branch" in repo_info
    assert "has_uncommitted_changes" in repo_info
    assert "remote_urls" in repo_info
    assert "is_detached" in repo_info


def test_json_output_is_valid_json():
    """Test that output is valid JSON that can be parsed."""
    repo = RepositoryInfo(path=Path("/test"))
    result = PullResult(repo=repo, status=PullStatus.SUCCESS, message="Success")

    json_output = output.format_json_output([repo], [result], Path("/test"), 1.0)

    # Should not raise exception
    data = json.loads(json_output)
    assert isinstance(data, dict)


def test_repository_info_to_dict():
    """Test RepositoryInfo.to_dict()."""
    repo = RepositoryInfo(
        path=Path("/test/repo"),
        current_branch="develop",
        has_uncommitted_changes=True,
        remote_urls=["origin", "upstream"],
        is_detached=False,
    )

    result = repo.to_dict()

    assert result["path"] == "/test/repo"
    assert result["current_branch"] == "develop"
    assert result["has_uncommitted_changes"] is True
    assert result["remote_urls"] == ["origin", "upstream"]
    assert result["is_detached"] is False


def test_pull_result_to_dict():
    """Test PullResult.to_dict()."""
    repo = RepositoryInfo(path=Path("/test"))
    result = PullResult(
        repo=repo,
        status=PullStatus.SUCCESS,
        message="Success",
        files_changed=5,
        insertions=20,
        deletions=10,
        duration=2.5,
        error_detail=None,
    )

    result_dict = result.to_dict()

    assert "repository" in result_dict
    assert result_dict["status"] == "success"
    assert result_dict["message"] == "Success"
    assert result_dict["files_changed"] == 5
    assert result_dict["insertions"] == 20
    assert result_dict["deletions"] == 10
    assert result_dict["duration"] == 2.5
    assert result_dict["error_detail"] is None
    assert result_dict["is_success"] is True
    assert result_dict["is_error"] is False
    assert result_dict["is_skipped"] is False

