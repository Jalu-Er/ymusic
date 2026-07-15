"""Tests for the ymusic lyrics subsystem."""

import urllib.error
import urllib.request

import pytest
from pytest_mock import MockerFixture

from ymusic.lyrics import LyricsError, LyricsNetworkError, LyricsNotFoundError
from ymusic.lyrics.model import Lyrics
from ymusic.lyrics.service import LyricsService


@pytest.mark.asyncio
async def test_lyrics_lookup_success(mocker: MockerFixture) -> None:
    """Test successful lyrics lookup."""
    service = LyricsService()

    # Mock urllib response
    mock_response = mocker.MagicMock()
    mock_response.read.return_value = (
        b'{"lyrics": "These are the song lyrics.\\nAnother line."}'
    )
    # mock context manager
    mock_response.__enter__.return_value = mock_response
    mock_urlopen = mocker.patch("urllib.request.urlopen", return_value=mock_response)

    lyrics = await service.get_lyrics("Artist Name", "Song Title")

    assert lyrics is not None
    assert isinstance(lyrics, Lyrics)
    assert lyrics.artist == "Artist Name"
    assert lyrics.title == "Song Title"
    assert lyrics.text == "These are the song lyrics.\nAnother line."

    mock_urlopen.assert_called_once()
    called_req = mock_urlopen.call_args[0][0]
    assert isinstance(called_req, urllib.request.Request)
    assert called_req.full_url == "https://api.lyrics.ovh/v1/Artist%20Name/Song%20Title"


@pytest.mark.asyncio
async def test_lyrics_lookup_not_found(mocker: MockerFixture) -> None:
    """Test lookup when lyrics are not found (HTTP 404)."""
    service = LyricsService()

    mock_err = urllib.error.HTTPError(
        "https://api.lyrics.ovh/v1/Fake/Song", 404, "Not Found", {}, None
    )
    mocker.patch("urllib.request.urlopen", side_effect=mock_err)

    with pytest.raises(LyricsNotFoundError):
        await service.get_lyrics("Fake", "Song")


@pytest.mark.asyncio
async def test_lyrics_lookup_http_error_other(mocker: MockerFixture) -> None:
    """Test lookup when HTTP error other than 404 is encountered."""
    service = LyricsService()

    mock_err = urllib.error.HTTPError(
        "https://api.lyrics.ovh/v1/Artist/Song", 500, "Internal Error", {}, None
    )
    mocker.patch("urllib.request.urlopen", side_effect=mock_err)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_lyrics_lookup_network_error(mocker: MockerFixture) -> None:
    """Test lookup during a network connection failure."""
    service = LyricsService()

    mock_err = urllib.error.URLError("Connection refused")
    mocker.patch("urllib.request.urlopen", side_effect=mock_err)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_lyrics_lookup_timeout(mocker: MockerFixture) -> None:
    """Test lookup timing out."""
    service = LyricsService()

    mocker.patch(
        "urllib.request.urlopen",
        side_effect=TimeoutError("Request timed out"),
    )

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_lyrics_lookup_invalid_json(mocker: MockerFixture) -> None:
    """Test lookup when server returns invalid JSON."""
    service = LyricsService()

    mock_response = mocker.MagicMock()
    mock_response.read.return_value = b"<html>server error</html>"
    mock_response.__enter__.return_value = mock_response
    mocker.patch("urllib.request.urlopen", return_value=mock_response)

    with pytest.raises(LyricsError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_lyrics_lookup_empty_inputs() -> None:
    """Test lookup with invalid/empty inputs."""
    service = LyricsService()

    assert await service.get_lyrics("   ", "Song") is None
    assert await service.get_lyrics("Artist", " ") is None
