"""Tests for the ymusic lyrics subsystem.

Covers metadata normalization, service retry behavior, HTTP request
timeout handling, DNS failure/connection refused handling, and real-world
regression cases using mock provider requests.
"""

import json
import socket
from typing import Any

import httpx
import pytest
from pytest_mock import MockerFixture

from ymusic.lyrics.exceptions import (
    LyricsError,
    LyricsNetworkError,
    LyricsNotFoundError,
)
from ymusic.lyrics.model import Lyrics
from ymusic.lyrics.normalizer import (
    build_lookup_variants,
    normalize_artist,
    normalize_title,
)
from ymusic.lyrics.service import LyricsService

# ── Normalizer Tests ─────────────────────────────────────────────


class TestNormalizeTitle:
    """Tests for title normalization."""

    def test_strips_official_music_video(self) -> None:
        result = normalize_title("Drown (Official Music Video)")
        assert result == "Drown"

    def test_strips_official_video(self) -> None:
        result = normalize_title("Secukupnya (Official Video)")
        assert result == "Secukupnya"

    def test_strips_official_audio(self) -> None:
        result = normalize_title("Blinding Lights (Official Audio)")
        assert result == "Blinding Lights"

    def test_strips_official_lyric_video(self) -> None:
        result = normalize_title("Happier Than Ever (Official Lyric Video)")
        assert result == "Happier Than Ever"

    def test_strips_lyrics_tag(self) -> None:
        result = normalize_title("Someone Like You Lyrics")
        assert result == "Someone Like You"

    def test_strips_lyric_video(self) -> None:
        result = normalize_title("Heat Waves [Lyric Video]")
        assert result == "Heat Waves"

    def test_strips_visualizer(self) -> None:
        result = normalize_title("As It Was (Visualizer)")
        assert result == "As It Was"

    def test_strips_hd_4k(self) -> None:
        result = normalize_title("Bohemian Rhapsody HD 4K")
        assert result == "Bohemian Rhapsody"

    def test_strips_remastered(self) -> None:
        result = normalize_title("Stairway to Heaven (Remastered 2014)")
        assert result == "Stairway to Heaven"

    def test_strips_mv(self) -> None:
        result = normalize_title("Spring Day MV")
        assert result == "Spring Day"

    def test_strips_feat(self) -> None:
        result = normalize_title("Closer feat. Halsey")
        assert result == "Closer"

    def test_strips_ft(self) -> None:
        result = normalize_title("See You Again ft. Charlie Puth")
        assert result == "See You Again"

    def test_strips_featuring(self) -> None:
        result = normalize_title("Lighters featuring Bruno Mars")
        assert result == "Lighters"

    def test_strips_multiple_brackets(self) -> None:
        result = normalize_title("Numb [Official Video] (Remastered) {HQ}")
        assert result == "Numb"

    def test_strips_resolution(self) -> None:
        result = normalize_title("Song Title 1080p")
        assert result == "Song Title"

    def test_preserves_clean_title(self) -> None:
        result = normalize_title("Yesterday")
        assert result == "Yesterday"

    def test_handles_empty_string(self) -> None:
        result = normalize_title("")
        assert result == ""

    def test_handles_only_noise(self) -> None:
        result = normalize_title("(Official Music Video)")
        assert result == ""

    def test_real_case_hindia(self) -> None:
        """Regression: Hindia — Secukupnya (Official Music Video)."""
        result = normalize_title("Secukupnya (Official Music Video)")
        assert result == "Secukupnya"

    def test_real_case_bmth(self) -> None:
        """Regression: BMTH — Drown (Official Video)."""
        result = normalize_title("Drown (Official Video)")
        assert result == "Drown"


class TestNormalizeArtist:
    """Tests for artist normalization."""

    def test_removes_topic_suffix(self) -> None:
        result = normalize_artist("Adele - Topic")
        assert result == "Adele"

    def test_removes_vevo_suffix(self) -> None:
        result = normalize_artist("TaylorSwiftVEVO")
        assert result == "TaylorSwift"

    def test_takes_first_from_comma_list(self) -> None:
        result = normalize_artist("Drake, Future, Metro Boomin")
        assert result == "Drake"

    def test_takes_first_from_ampersand(self) -> None:
        result = normalize_artist("Simon & Garfunkel")
        assert result == "Simon"

    def test_takes_first_from_x_collab(self) -> None:
        result = normalize_artist("Skrillex x Diplo")
        assert result == "Skrillex"

    def test_preserves_clean_artist(self) -> None:
        result = normalize_artist("Radiohead")
        assert result == "Radiohead"

    def test_handles_brackets(self) -> None:
        result = normalize_artist("BTS (방탄소년단)")
        assert result == "BTS"

    def test_handles_empty_string(self) -> None:
        result = normalize_artist("")
        assert result == ""


class TestBuildLookupVariants:
    """Tests for variant generation."""

    def test_produces_original_first(self) -> None:
        variants = build_lookup_variants("Artist", "Title")
        assert variants[0] == ("Artist", "Title")

    def test_deduplicates(self) -> None:
        variants = build_lookup_variants("Artist", "Title")
        assert len(variants) == len(set(variants))

    def test_produces_cleaned_variants(self) -> None:
        variants = build_lookup_variants(
            "BandVEVO",
            "Song (Official Music Video)",
        )
        assert ("BandVEVO", "Song (Official Music Video)") in variants
        assert ("BandVEVO", "Song") in variants
        assert ("Band", "Song") in variants

    def test_handles_separator_in_title(self) -> None:
        """When title contains 'Artist - Song', extract both."""
        variants = build_lookup_variants(
            "Unknown",
            "Hindia - Secukupnya",
        )
        artist_title_pairs = {(a, t) for a, t in variants}
        assert ("Hindia", "Secukupnya") in artist_title_pairs

    def test_never_empty_pairs(self) -> None:
        variants = build_lookup_variants("A", "T")
        for artist, title in variants:
            assert artist
            assert title

    def test_real_case_noisy_youtube(self) -> None:
        """Real-world regression: noisy YouTube metadata."""
        variants = build_lookup_variants(
            "Bring Me The Horizon",
            "Drown (Official Music Video)",
        )
        assert (
            "Bring Me The Horizon",
            "Drown",
        ) in variants


# ── Service Tests with Mocks ─────────────────────────────────────


def _make_lrclib_response(
    *,
    artist: str = "Artist",
    title: str = "Song",
    plain: str = "Lyrics text here.",
) -> list[dict[str, Any]]:
    """Build a mock LRCLIB search response payload."""
    return [
        {
            "id": 1,
            "trackName": title,
            "artistName": artist,
            "plainLyrics": plain,
            "syncedLyrics": None,
        }
    ]


@pytest.mark.asyncio
async def test_service_success(mocker: MockerFixture) -> None:
    """Test successful lyrics lookup using httpx.AsyncClient."""
    service = LyricsService()

    mock_resp = mocker.MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.text = json.dumps(
        _make_lrclib_response(
            artist="Radiohead",
            title="Creep",
            plain="When you were here before...",
        )
    )
    mock_resp.raise_for_status = mocker.Mock()

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.return_value = mock_resp

    lyrics = await service.get_lyrics("Radiohead", "Creep")

    assert lyrics is not None
    assert isinstance(lyrics, Lyrics)
    assert lyrics.artist == "Radiohead"
    assert lyrics.title == "Creep"
    assert "When you were here" in lyrics.text
    mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_service_not_found(mocker: MockerFixture) -> None:
    """Test lookup when no lyrics exist (returns empty array)."""
    service = LyricsService()

    mock_resp = mocker.MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.text = "[]"
    mock_resp.raise_for_status = mocker.Mock()

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.return_value = mock_resp

    with pytest.raises(LyricsNotFoundError):
        await service.get_lyrics("Nonexistent", "Song")


@pytest.mark.asyncio
async def test_service_http_404_error(mocker: MockerFixture) -> None:
    """Test lookup returns HTTP 404 (immediate fail, no retry)."""
    service = LyricsService()

    request = httpx.Request("GET", "https://lrclib.net/api/search")
    mock_resp = mocker.MagicMock(spec=httpx.Response)
    mock_resp.status_code = 404
    mock_resp.reason_phrase = "Not Found"

    # Construct the HTTPStatusError correctly
    err = httpx.HTTPStatusError("Lyrics not found", request=request, response=mock_resp)
    mock_resp.raise_for_status.side_effect = err

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.return_value = mock_resp

    with pytest.raises(LyricsNotFoundError):
        await service.get_lyrics("Artist", "Song")

    # Should fail immediately on 404 and try the next variant, but if
    # it also 404s, the entire service raises LyricsNotFoundError.
    # Total calls should equal the number of variants tried (we have
    # 1 variant for "Artist - Song").
    # Wait, the build_lookup_variants for "Artist" and "Song" generates
    # 2 unique variants:
    # 1. ("Artist", "Song")
    # 2. ("Artist", "Song") -> which is deduplicated.
    # So actually only 1 variant is executed.
    assert mock_get.call_count == 1


@pytest.mark.asyncio
async def test_service_http_500_transient_retry(mocker: MockerFixture) -> None:
    """Test HTTP 500 error causes retry and eventually raises LyricsNetworkError."""
    service = LyricsService()

    request = httpx.Request("GET", "https://lrclib.net/api/search")
    mock_resp = mocker.MagicMock(spec=httpx.Response)
    mock_resp.status_code = 500
    mock_resp.reason_phrase = "Internal Server Error"

    err = httpx.HTTPStatusError("Server Error", request=request, response=mock_resp)
    mock_resp.raise_for_status.side_effect = err

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.return_value = mock_resp

    # Speed up tests by patching asyncio.sleep to not delay
    mocker.patch("asyncio.sleep", new_callable=mocker.AsyncMock)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")

    # Verifies that it retries the 500 error up to 3 times for the first variant,
    # then stops (due to network failure) and does not try other variants.
    assert mock_get.call_count == 3


@pytest.mark.asyncio
async def test_service_dns_failure(mocker: MockerFixture) -> None:
    """Test lookup handles DNS failures and raises LyricsNetworkError."""
    service = LyricsService()

    request = httpx.Request("GET", "https://lrclib.net/api/search")
    # Wrap socket gaierror inside httpx.ConnectError
    gai_err = socket.gaierror(-2, "Name or service not known")
    conn_err = httpx.ConnectError("DNS failed", request=request)
    conn_err.__cause__ = gai_err

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.side_effect = conn_err
    mocker.patch("asyncio.sleep", new_callable=mocker.AsyncMock)

    with pytest.raises(LyricsNetworkError) as exc_info:
        await service.get_lyrics("Artist", "Song")

    assert "DNS" in str(exc_info.value)
    assert mock_get.call_count == 3


@pytest.mark.asyncio
async def test_service_connection_refused(mocker: MockerFixture) -> None:
    """Test lookup handles Connection Refused and raises LyricsNetworkError."""
    service = LyricsService()

    request = httpx.Request("GET", "https://lrclib.net/api/search")
    refused_err = ConnectionRefusedError("Connection refused")
    conn_err = httpx.ConnectError("Connection refused", request=request)
    conn_err.__cause__ = refused_err

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.side_effect = conn_err
    mocker.patch("asyncio.sleep", new_callable=mocker.AsyncMock)

    with pytest.raises(LyricsNetworkError) as exc_info:
        await service.get_lyrics("Artist", "Song")

    assert "refused" in str(exc_info.value).lower()
    assert mock_get.call_count == 3


@pytest.mark.asyncio
async def test_service_timeout(mocker: MockerFixture) -> None:
    """Test lookup handles request timeout and raises LyricsNetworkError."""
    service = LyricsService()

    request = httpx.Request("GET", "https://lrclib.net/api/search")
    timeout_err = httpx.TimeoutException("Connection timed out", request=request)

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.side_effect = timeout_err
    mocker.patch("asyncio.sleep", new_callable=mocker.AsyncMock)

    with pytest.raises(LyricsNetworkError) as exc_info:
        await service.get_lyrics("Artist", "Song")

    assert "timed out" in str(exc_info.value).lower()
    assert mock_get.call_count == 3


@pytest.mark.asyncio
async def test_service_invalid_json(mocker: MockerFixture) -> None:
    """Test lookup when response has invalid JSON format."""
    service = LyricsService()

    mock_resp = mocker.MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.text = "<html>Error</html>"
    mock_resp.raise_for_status = mocker.Mock()

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.return_value = mock_resp

    with pytest.raises(LyricsError) as exc_info:
        await service.get_lyrics("Artist", "Song")

    assert "JSON" in str(exc_info.value)


@pytest.mark.asyncio
async def test_service_empty_inputs() -> None:
    """Test lookup with empty inputs returns None without network calls."""
    service = LyricsService()
    assert await service.get_lyrics("   ", "Song") is None
    assert await service.get_lyrics("Artist", " ") is None


@pytest.mark.asyncio
async def test_service_progressive_retry_success(mocker: MockerFixture) -> None:
    """Test progressive retry with normalization.

    First query is noisy and returns empty, second query is clean and succeeds.
    """
    service = LyricsService()

    call_count = 0

    async def _mock_get(url: str, headers: Any = None) -> httpx.Response:
        nonlocal call_count
        call_count += 1

        mock_resp = mocker.MagicMock(spec=httpx.Response)
        mock_resp.status_code = 200
        mock_resp.raise_for_status = mocker.Mock()

        # If URL contains brackets, it's the raw query → return empty array
        if "%28" in url or "(" in url:
            mock_resp.text = "[]"
        else:
            # Normalized query → return successful payload
            mock_resp.text = json.dumps(
                _make_lrclib_response(
                    artist="BMTH",
                    title="Drown",
                    plain="What doesn't kill you makes you wish you were dead",
                )
            )
        return mock_resp

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.side_effect = _mock_get

    lyrics = await service.get_lyrics(
        "Bring Me The Horizon",
        "Drown (Official Music Video)",
    )

    assert lyrics is not None
    assert lyrics.artist == "BMTH"
    assert lyrics.title == "Drown"
    assert "kill you" in lyrics.text
    # 2 variants should have been tried:
    # 1. ("Bring Me The Horizon", "Drown (Official Music Video)") -> 404 (empty)
    # 2. ("Bring Me The Horizon", "Drown") -> Success
    assert call_count == 2


@pytest.mark.asyncio
async def test_service_network_error_halts_progression(mocker: MockerFixture) -> None:
    """Test that a network error on the first attempt halts further variants."""
    service = LyricsService()

    request = httpx.Request("GET", "https://lrclib.net/api/search")
    timeout_err = httpx.TimeoutException("Timed out", request=request)

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.side_effect = timeout_err
    mocker.patch("asyncio.sleep", new_callable=mocker.AsyncMock)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics(
            "Hindia",
            "Secukupnya (Official Video)",
        )

    # First variant is tried, fails after 3 connection retries,
    # and halts. No subsequent variants are tried.
    assert mock_get.call_count == 3


@pytest.mark.asyncio
async def test_service_skips_entries_without_plain_lyrics(
    mocker: MockerFixture,
) -> None:
    """Test that entries without plain text lyrics are ignored."""
    service = LyricsService()

    payload = [
        {
            "id": 1,
            "trackName": "Song",
            "artistName": "Artist",
            "plainLyrics": "",
            "syncedLyrics": "[00:10] synced lyrics only",
        },
        {
            "id": 2,
            "trackName": "Song",
            "artistName": "Artist",
            "plainLyrics": "This is plain text lyrics.",
            "syncedLyrics": None,
        },
    ]

    mock_resp = mocker.MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.text = json.dumps(payload)
    mock_resp.raise_for_status = mocker.Mock()

    mock_get = mocker.patch("httpx.AsyncClient.get", new_callable=mocker.AsyncMock)
    mock_get.return_value = mock_resp

    lyrics = await service.get_lyrics("Artist", "Song")

    assert lyrics is not None
    assert lyrics.text == "This is plain text lyrics."
