"""
Pytest configuration and shared fixtures.

This module contains fixtures that are shared across the test suite.
"""

import pytest
from pathlib import Path
import tempfile


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_repo_structure(temp_dir):
    """
    Create a temporary directory structure with mock git repositories.
    
    Structure:
    temp_dir/
    ├── repo1/.git/
    ├── repo2/.git/
    ├── subdir/
    │   └── repo3/.git/
    └── non_repo/
    """
    # Create repos with .git directories
    for repo_name in ["repo1", "repo2"]:
        repo_path = temp_dir / repo_name
        repo_path.mkdir()
        (repo_path / ".git").mkdir()
    
    # Create nested repo
    subdir = temp_dir / "subdir"
    subdir.mkdir()
    repo3 = subdir / "repo3"
    repo3.mkdir()
    (repo3 / ".git").mkdir()
    
    # Create non-repo directory
    (temp_dir / "non_repo").mkdir()
    
    return temp_dir

