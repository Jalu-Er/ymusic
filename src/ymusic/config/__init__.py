"""Configuration subsystem for ymusic.

Provides class models, default generation, validation, and loader utilities.
"""

from ymusic.config.loader import (
    load_config,
    resolve_config_path,
    resolve_default_db_path,
    resolve_default_log_path,
)
from ymusic.config.model import (
    Configuration,
    DatabaseConfig,
    LoggingConfig,
    PlayerConfig,
    SearchConfig,
)

__all__ = [
    "Configuration",
    "DatabaseConfig",
    "LoggingConfig",
    "PlayerConfig",
    "SearchConfig",
    "load_config",
    "resolve_config_path",
    "resolve_default_db_path",
    "resolve_default_log_path",
]
