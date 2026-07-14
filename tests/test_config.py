"""Tests for the ymusic configuration system."""

from pathlib import Path

import pytest

from ymusic.config import (
    load_config,
    resolve_config_path,
    resolve_default_db_path,
    resolve_default_log_path,
)


def test_resolve_config_path_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test config path resolution via YMUSIC_CONFIG_PATH env var."""
    custom_path = "/tmp/custom_config.toml"
    monkeypatch.setenv("YMUSIC_CONFIG_PATH", custom_path)
    assert resolve_config_path() == Path(custom_path).resolve()


def test_resolve_config_path_xdg(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test config path resolution via XDG_CONFIG_HOME env var."""
    monkeypatch.delenv("YMUSIC_CONFIG_PATH", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", "/tmp/xdg_config")
    assert resolve_config_path() == Path("/tmp/xdg_config/ymusic/config.toml")


def test_resolve_config_path_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test config path resolution with default fallbacks."""
    monkeypatch.delenv("YMUSIC_CONFIG_PATH", raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    expected = Path.home() / ".config" / "ymusic" / "config.toml"
    assert resolve_config_path() == expected


def test_resolve_default_db_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test default database path resolution."""
    monkeypatch.setenv("XDG_DATA_HOME", "/tmp/data")
    assert resolve_default_db_path() == Path("/tmp/data/ymusic/ymusic.db")

    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    expected = Path.home() / ".local" / "share" / "ymusic" / "ymusic.db"
    assert resolve_default_db_path() == expected


def test_resolve_default_log_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test default log path resolution."""
    monkeypatch.setenv("XDG_STATE_HOME", "/tmp/state")
    assert resolve_default_log_path() == Path("/tmp/state/ymusic/ymusic.log")

    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    expected = Path.home() / ".local" / "state" / "ymusic" / "ymusic.log"
    assert resolve_default_log_path() == expected


def test_load_config_writes_default(tmp_path: Path) -> None:
    """Test that load_config creates the file and writes defaults if missing."""
    config_file = tmp_path / "config.toml"
    assert not config_file.exists()

    config = load_config(config_file)
    assert config_file.exists()
    assert config.player.default_volume == 80
    assert config.search.max_results == 20
    assert config.logging.level == "INFO"


def test_load_config_valid_custom_values(tmp_path: Path) -> None:
    """Test loading valid custom settings from file."""
    config_file = tmp_path / "config.toml"
    content = (
        "[player]\n"
        "default_volume = 50\n"
        "[search]\n"
        "max_results = 10\n"
        "[logging]\n"
        'level = "DEBUG"\n'
        'file_path = "/tmp/custom.log"\n'
        "[database]\n"
        'db_path = "/tmp/custom.db"\n'
    )
    config_file.write_text(content, encoding="utf-8")

    config = load_config(config_file)
    assert config.player.default_volume == 50
    assert config.search.max_results == 10
    assert config.logging.level == "DEBUG"
    assert config.logging.file_path == Path("/tmp/custom.log")
    assert config.database.db_path == Path("/tmp/custom.db")


def test_load_config_invalid_toml(tmp_path: Path) -> None:
    """Test loading invalid TOML syntax raises ValueError."""
    config_file = tmp_path / "config.toml"
    config_file.write_text("[player\ndefault_volume = 50", encoding="utf-8")

    with pytest.raises(ValueError, match="Failed to parse TOML configuration"):
        load_config(config_file)


@pytest.mark.parametrize(
    "section,key,val,err_msg",
    [
        ("player", "default_volume", -1, "default_volume must be between 0 and 100"),
        ("player", "default_volume", 101, "default_volume must be between 0 and 100"),
        ("search", "max_results", 0, "max_results must be greater than 0"),
        ("search", "max_results", -5, "max_results must be greater than 0"),
        ("logging", "level", '"INVALID"', "Unsupported log level"),
    ],
)
def test_load_config_validation_errors(
    tmp_path: Path, section: str, key: str, val: int | str, err_msg: str
) -> None:
    """Test loading invalid configurations raises validation ValueError."""
    config_file = tmp_path / "config.toml"
    content = f"[{section}]\n{key} = {val}\n"
    config_file.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match=err_msg):
        load_config(config_file)
