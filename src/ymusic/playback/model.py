"""Playback state models."""

from enum import Enum


class PlaybackState(Enum):
    """Represents the possible states of the playback engine."""

    IDLE = "idle"
    STARTING = "starting"
    PLAYING = "playing"
    PAUSED = "paused"
    STOPPING = "stopping"
    FAILED = "failed"
