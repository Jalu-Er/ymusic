"""Search domain models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchResult:
    """Represents a normalized YouTube search result."""

    id: str
    title: str
    artist: str
    duration: int  # in seconds
    url: str

    def __post_init__(self) -> None:
        """Validate search result values post-initialization."""
        if not self.id:
            raise ValueError("SearchResult id cannot be empty.")
        if not self.title:
            raise ValueError("SearchResult title cannot be empty.")
        if self.duration < 0:
            raise ValueError("SearchResult duration cannot be negative.")
        if not self.url:
            raise ValueError("SearchResult url cannot be empty.")
