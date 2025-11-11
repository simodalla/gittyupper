"""
Unit tests for config module.
"""

import tempfile
from pathlib import Path

import pytest
import yaml

from gittyupper import config
from gittyupper.models import Configuration


def test_find_config_files_none_exist(monkeypatch, tmp_path):
    """Test finding config files when none exist."""
    # Mock home directory and cwd
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    files = config.find_config_files()
    assert files == []


def test_find_config_files_user_config_exists(monkeypatch, tmp_path):
    """Test finding user config file."""
    # Create user config
    config_dir = tmp_path / ".config" / "gittyupper"
    config_dir.mkdir(parents=True)
    config_file = config_dir / "config.yaml"
    config_file.write_text("defaults:\n  jobs: 8\n")

    # Mock home directory
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    files = config.find_config_files()
    assert len(files) == 1
    assert files[0] == config_file


def test_find_config_files_project_config_exists(monkeypatch, tmp_path):
    """Test finding project config file."""
    # Create project config
    config_file = tmp_path / ".gittyupper.yaml"
    config_file.write_text("defaults:\n  jobs: 4\n")

    monkeypatch.chdir(tmp_path)

    files = config.find_config_files()
    assert len(files) == 1
    assert files[0].name == ".gittyupper.yaml"


def test_find_config_files_both_exist(monkeypatch, tmp_path):
    """Test finding both user and project config files."""
    # Create user config
    config_dir = tmp_path / ".config" / "gittyupper"
    config_dir.mkdir(parents=True)
    user_config = config_dir / "config.yaml"
    user_config.write_text("defaults:\n  jobs: 8\n")

    # Create project config
    project_config = tmp_path / ".gittyupper.yaml"
    project_config.write_text("defaults:\n  jobs: 4\n")

    # Mock home and cwd
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    files = config.find_config_files()
    assert len(files) == 2
    assert files[0] == user_config
    assert files[1].name == ".gittyupper.yaml"


def test_load_yaml_config_valid():
    """Test loading valid YAML config."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump({"defaults": {"jobs": 8}}, f)
        f.flush()
        path = Path(f.name)

    try:
        loaded = config.load_yaml_config(path)
        assert loaded == {"defaults": {"jobs": 8}}
    finally:
        path.unlink()


def test_load_yaml_config_empty_file():
    """Test loading empty YAML config."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        path = Path(f.name)

    try:
        loaded = config.load_yaml_config(path)
        assert loaded == {}
    finally:
        path.unlink()


def test_load_yaml_config_file_not_found():
    """Test loading non-existent config file."""
    with pytest.raises(FileNotFoundError):
        config.load_yaml_config(Path("/nonexistent/config.yaml"))


def test_load_yaml_config_invalid_yaml():
    """Test loading invalid YAML."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("invalid: yaml: content:\n  - broken")
        f.flush()
        path = Path(f.name)

    try:
        with pytest.raises(yaml.YAMLError):
            config.load_yaml_config(path)
    finally:
        path.unlink()


def test_merge_configs_empty():
    """Test merging empty configs."""
    result = config.merge_configs({}, {})
    assert result == {}


def test_merge_configs_simple():
    """Test merging simple configs."""
    config1 = {"a": 1, "b": 2}
    config2 = {"b": 3, "c": 4}

    result = config.merge_configs(config1, config2)

    assert result == {"a": 1, "b": 3, "c": 4}


def test_merge_configs_nested():
    """Test merging nested configs."""
    config1 = {"defaults": {"jobs": 4, "depth": 10}, "exclusions": ["node_modules"]}
    config2 = {"defaults": {"jobs": 8}, "inclusions": ["work-*"]}

    result = config.merge_configs(config1, config2)

    assert result["defaults"]["jobs"] == 8  # Overridden
    assert result["defaults"]["depth"] == 10  # Kept from config1
    assert result["exclusions"] == ["node_modules"]
    assert result["inclusions"] == ["work-*"]


def test_merge_configs_multiple():
    """Test merging multiple configs."""
    config1 = {"a": 1}
    config2 = {"b": 2}
    config3 = {"c": 3}

    result = config.merge_configs(config1, config2, config3)

    assert result == {"a": 1, "b": 2, "c": 3}


def test_config_dict_to_object_empty():
    """Test converting empty config dict to object."""
    cfg = config.config_dict_to_object({})

    assert isinstance(cfg, Configuration)
    assert cfg.concurrency == 4  # Default
    assert cfg.git_options.timeout == 30  # Default


def test_config_dict_to_object_full():
    """Test converting full config dict to object."""
    config_dict = {
        "defaults": {"depth": 5, "jobs": 8, "verbose": True},
        "exclusions": ["node_modules", ".venv"],
        "inclusions": ["work-*"],
        "git": {"timeout": 60},
        "output": {"color": False},
    }

    cfg = config.config_dict_to_object(config_dict)

    assert cfg.concurrency == 8
    assert cfg.scan_options.max_depth == 5
    assert cfg.scan_options.exclusions == ["node_modules", ".venv"]
    assert cfg.scan_options.inclusions == ["work-*"]
    assert cfg.git_options.timeout == 60
    assert cfg.output_options.color is False
    assert cfg.output_options.verbose is True


def test_load_configuration_no_files(monkeypatch, tmp_path):
    """Test loading configuration when no files exist."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    cfg = config.load_configuration()

    assert isinstance(cfg, Configuration)
    assert cfg.concurrency == 4  # Default


def test_load_configuration_with_user_config(monkeypatch, tmp_path):
    """Test loading configuration from user config."""
    # Create user config
    config_dir = tmp_path / ".config" / "gittyupper"
    config_dir.mkdir(parents=True)
    config_file = config_dir / "config.yaml"

    config_data = {"defaults": {"jobs": 10}, "exclusions": ["test*"]}
    with open(config_file, "w") as f:
        yaml.dump(config_data, f)

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    cfg = config.load_configuration()

    assert cfg.concurrency == 10
    assert cfg.scan_options.exclusions == ["test*"]


def test_load_configuration_with_project_config(monkeypatch, tmp_path):
    """Test loading configuration from project config."""
    # Create project config
    config_file = tmp_path / ".gittyupper.yaml"

    config_data = {"defaults": {"depth": 3}, "git": {"timeout": 120}}
    with open(config_file, "w") as f:
        yaml.dump(config_data, f)

    monkeypatch.chdir(tmp_path)

    cfg = config.load_configuration()

    assert cfg.scan_options.max_depth == 3
    assert cfg.git_options.timeout == 120


def test_load_configuration_with_specific_file(tmp_path):
    """Test loading configuration from specific file."""
    # Create config file
    config_file = tmp_path / "custom-config.yaml"

    config_data = {"defaults": {"jobs": 16, "verbose": True}, "output": {"color": False}}
    with open(config_file, "w") as f:
        yaml.dump(config_data, f)

    cfg = config.load_configuration(config_file)

    assert cfg.concurrency == 16
    assert cfg.output_options.verbose is True
    assert cfg.output_options.color is False


def test_load_configuration_merge_priority(monkeypatch, tmp_path):
    """Test that project config overrides user config."""
    # Create user config
    config_dir = tmp_path / ".config" / "gittyupper"
    config_dir.mkdir(parents=True)
    user_config = config_dir / "config.yaml"

    user_data = {"defaults": {"jobs": 4, "depth": 10}}
    with open(user_config, "w") as f:
        yaml.dump(user_data, f)

    # Create project config (should override)
    project_config = tmp_path / ".gittyupper.yaml"
    project_data = {"defaults": {"jobs": 8}}  # Override jobs, keep depth
    with open(project_config, "w") as f:
        yaml.dump(project_data, f)

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)

    cfg = config.load_configuration()

    assert cfg.concurrency == 8  # From project config
    assert cfg.scan_options.max_depth == 10  # From user config
