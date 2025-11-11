"""
Configuration management.

This module handles loading and managing configuration from files and CLI args.
"""

from pathlib import Path
from typing import Any

import yaml

from gittyupper.models import Configuration, GitOptions, OutputOptions, ScanOptions


def find_config_files() -> list[Path]:
    """
    Find configuration files in standard locations.

    Searches in order of priority (lowest to highest):
    1. ~/.config/gittyupper/config.yaml (user config)
    2. ./.gittyupper.yaml (project config in current directory)

    Returns:
        List of paths to existing configuration files, ordered by priority
    """
    config_files = []

    # User config
    user_config = Path.home() / ".config" / "gittyupper" / "config.yaml"
    if user_config.exists():
        config_files.append(user_config)

    # Project config (current directory)
    project_config = Path(".gittyupper.yaml")
    if project_config.exists():
        config_files.append(project_config)

    return config_files


def load_yaml_config(config_path: Path) -> dict[str, Any]:
    """
    Load configuration from a YAML file.

    Args:
        config_path: Path to the YAML configuration file

    Returns:
        Dictionary containing configuration values

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If file is not valid YAML
    """
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path) as f:
        config = yaml.safe_load(f)

    return config or {}


def merge_configs(*configs: dict[str, Any]) -> dict[str, Any]:
    """
    Merge multiple configuration dictionaries.

    Later configs override earlier ones. Nested dictionaries are merged recursively.

    Args:
        *configs: Configuration dictionaries to merge

    Returns:
        Merged configuration dictionary
    """
    result: dict[str, Any] = {}

    for config in configs:
        for key, value in config.items():
            if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                # Recursively merge nested dictionaries
                result[key] = merge_configs(result[key], value)
            else:
                # Override with new value
                result[key] = value

    return result


def load_configuration(config_file: Path | None = None) -> Configuration:
    """
    Load configuration from files.

    Configuration is loaded from (in order of priority):
    1. User config: ~/.config/gittyupper/config.yaml
    2. Project config: ./.gittyupper.yaml
    3. Specified config file (if provided)

    Args:
        config_file: Optional specific config file to load (highest priority)

    Returns:
        Configuration object with merged settings
    """
    # Start with empty config
    merged_config: dict[str, Any] = {}

    # Load from standard locations
    for config_path in find_config_files():
        try:
            file_config = load_yaml_config(config_path)
            merged_config = merge_configs(merged_config, file_config)
        except (FileNotFoundError, yaml.YAMLError) as e:
            # Skip files that can't be loaded
            print(f"Warning: Could not load config from {config_path}: {e}")
            continue

    # Load from specified config file (highest priority)
    if config_file:
        try:
            file_config = load_yaml_config(config_file)
            merged_config = merge_configs(merged_config, file_config)
        except (FileNotFoundError, yaml.YAMLError) as e:
            print(f"Warning: Could not load config from {config_file}: {e}")

    # Convert to Configuration object
    return config_dict_to_object(merged_config)


def config_dict_to_object(config: dict[str, Any]) -> Configuration:
    """
    Convert configuration dictionary to Configuration object.

    Args:
        config: Configuration dictionary from YAML

    Returns:
        Configuration object with proper types
    """
    defaults = config.get("defaults", {})
    exclusions = config.get("exclusions", [])
    inclusions = config.get("inclusions", [])
    git_config = config.get("git", {})
    output_config = config.get("output", {})

    scan_opts = ScanOptions(
        max_depth=defaults.get("depth"),
        exclusions=exclusions,
        inclusions=inclusions,
        follow_symlinks=defaults.get("follow_symlinks", False),
    )

    git_opts = GitOptions(
        timeout=git_config.get("timeout", 30),
        dry_run=defaults.get("dry_run", False),
    )

    output_opts = OutputOptions(
        color=output_config.get("color", True),
        verbose=defaults.get("verbose", False),
        quiet=defaults.get("quiet", False),
    )

    return Configuration(
        scan_options=scan_opts,
        git_options=git_opts,
        output_options=output_opts,
        concurrency=defaults.get("jobs", 4),
    )
