"""
Output formatting and display.

This module handles formatting and displaying results with colors and JSON.
"""

import json
from pathlib import Path


def format_json_output(
    repositories: list,
    results: list,
    root_path: Path,
    total_time: float,
) -> str:
    """
    Format output as JSON.

    Args:
        repositories: List of RepositoryInfo objects
        results: List of PullResult objects
        root_path: Root path that was scanned
        total_time: Total execution time in seconds

    Returns:
        JSON string
    """
    # Calculate statistics
    success_count = sum(1 for r in results if r.is_success)
    error_count = sum(1 for r in results if r.is_error)
    skipped_count = sum(1 for r in results if r.is_skipped)

    output = {
        "version": "0.1.0",
        "root_path": str(root_path),
        "execution_time": round(total_time, 2),
        "summary": {
            "total_repositories": len(repositories),
            "success": success_count,
            "skipped": skipped_count,
            "failed": error_count,
        },
        "repositories": [r.to_dict() for r in results],
    }

    return json.dumps(output, indent=2)
