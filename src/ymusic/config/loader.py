"""Configuration loading, writing, and path resolution."""

import os
import tomllib
from pathlib import Path

from ymusic.config.model import (
    Configuration,
    DatabaseConfig,
    LoggingConfig,
    PlayerConfig,
    SearchConfig,
)


def resolve_config_path() -> Path:
    """Resolve the path to the configuration file.

    Priority:
    1. YMUSIC_CONFIG_PATH environment variable.
    2. XDG_CONFIG_HOME/ymusic/config.toml.
    3. ~/.config/ymusic/config.toml.

    Returns:
        Path: Resolved configuration path.
    """
    env_path = os.getenv("YMUSIC_CONFIG_PATH")
    if env_path:
        return Path(env_path).resolve()

    xdg_config = os.getenv("XDG_CONFIG_HOME")
    if xdg_config:
        return Path(xdg_config).resolve() / "ymusic" / "config.toml"

    return Path.home() / ".config" / "ymusic" / "config.toml"


def resolve_default_db_path() -> Path:
    """Resolve the default SQLite database path.

    Returns:
        Path: Default database path.
    """
    xdg_data = os.getenv("XDG_DATA_HOME")
    if xdg_data:
        return Path(xdg_data).resolve() / "ymusic" / "ymusic.db"
    return Path.home() / ".local" / "share" / "ymusic" / "ymusic.db"


def resolve_default_log_path() -> Path:
    """Resolve the default log file path.

    Returns:
        Path: Default log file path.
    """
    xdg_state = os.getenv("XDG_STATE_HOME")
    if xdg_state:
        return Path(xdg_state).resolve() / "ymusic" / "ymusic.log"
    return Path.home() / ".local" / "state" / "ymusic" / "ymusic.log"


def load_config(path: Path | None = None) -> Configuration:
    """Load configuration from the specified path or resolve default path.

    If the configuration file does not exist, it writes the default configuration
    and loads it.

    Args:
        path: Optional custom configuration path to load from.

    Returns:
        Configuration: Validated configuration object.

    Raises:
        ValueError: If configuration TOML parsing or validation fails.
    """
    config_path = path or resolve_config_path()

    if not config_path.exists():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        default_toml = (
            "# ymusic configuration file\n\n"
            "[player]\n"
            "# Default playback volume (0-100)\n"
            "default_volume = 80\n\n"
            "[search]\n"
            "# Maximum number of search results to display\n"
            "max_results = 20\n\n"
            "[logging]\n"
            "# Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)\n"
            'level = "INFO"\n'
            "# Optional custom log file path (uncomment to override)\n"
            '# file_path = ""\n\n'
            "[database]\n"
            "# Optional custom database path (uncomment to override)\n"
            '# db_path = ""\n'
        )
        config_path.write_text(default_toml, encoding="utf-8")

    try:
        with config_path.open("rb") as f:
            data = tomllib.load(f)
    except Exception as e:
        raise ValueError(f"Failed to parse TOML configuration: {e}") from e

    player_data = data.get("player", {})
    search_data = data.get("search", {})
    logging_data = data.get("logging", {})
    database_data = data.get("database", {})

    player_config = PlayerConfig(default_volume=player_data.get("default_volume", 80))

    search_config = SearchConfig(max_results=search_data.get("max_results", 20))

    log_file_str = logging_data.get("file_path", "")
    log_file = (
        Path(log_file_str).expanduser().resolve()
        if log_file_str
        else resolve_default_log_path()
    )
    logging_config = LoggingConfig(
        level=logging_data.get("level", "INFO"), file_path=log_file
    )

    db_path_str = database_data.get("db_path", "")
    db_path = (
        Path(db_path_str).expanduser().resolve()
        if db_path_str
        else resolve_default_db_path()
    )
    database_config = DatabaseConfig(db_path=db_path)

    config = Configuration(
        player=player_config,
        search=search_config,
        logging=logging_config,
        database=database_config,
    )

    config.validate()

    return config
