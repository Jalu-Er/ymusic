"""Initial tests verifying package structure and metadata."""

import ymusic


def test_version() -> None:
    """Verify that the package defines a __version__ string."""
    assert ymusic.__version__ == "0.1.0-dev"
