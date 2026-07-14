"""Application module for ymusic.

This module owns the application startup, lifecycle management, and dependency
initialization.
"""

from ymusic.app.application import Application
from ymusic.app.main import main

__all__ = ["Application", "main"]
