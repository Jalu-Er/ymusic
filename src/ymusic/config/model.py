"""Configuration data models and validation logic."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PlayerConfig:
    """Configuration settings for the playback engine."""

    default_volume: int = 80

    def validate(self) -> None:
        """Validate player configuration.

        Raises:
            ValueError: If volume is not between 0 and 100.
        """
        if not (0 <= self.default_volume <= 100):
            raise ValueError("default_volume must be between 0 and 100")


@dataclass(frozen=True)
class SearchConfig:
    """Configuration settings for the search provider."""

    max_results: int = 20

    def validate(self) -> None:
        """Validate search configuration.

        Raises:
            ValueError: If max_results is 0 or negative.
        """
        if self.max_results <= 0:
            raise ValueError("max_results must be greater than 0")


@dataclass(frozen=True)
class LoggingConfig:
    """Configuration settings for logging."""

    level: str = "INFO"
    file_path: Path = field(default_factory=Path)

    def validate(self) -> None:
        """Validate logging configuration.

        Raises:
            ValueError: If logging level is unsupported.
        """
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if self.level.upper() not in valid_levels:
            raise ValueError(
                f"Unsupported log level '{self.level}'. Valid levels: {valid_levels}"
            )


@dataclass(frozen=True)
class DatabaseConfig:
    """Configuration settings for storage/database."""

    db_path: Path = field(default_factory=Path)


@dataclass(frozen=True)
class Configuration:
    """Root configuration object representing ymusic settings."""

    player: PlayerConfig = field(default_factory=PlayerConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)

    def validate(self) -> None:
        """Validate all configuration sections.

        Raises:
            ValueError: If any configuration value is invalid.
        """
        self.player.validate()
        self.search.validate()
        self.logging.validate()
