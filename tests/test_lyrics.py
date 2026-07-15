"""Tests for the ymusic lyrics subsystem.

Covers metadata normalization, service retry behavior,
provider fallback, and real-world regression cases.
"""

import json
import urllib.error
import urllib.request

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


# ── Service Tests ────────────────────────────────────────────────


def _make_lrclib_response(
    *,
    artist: str = "Artist",
    title: str = "Song",
    plain: str = "Lyrics text here.",
) -> bytes:
    """Build a mock LRCLIB search response."""
    return json.dumps(
        [
            {
                "id": 1,
                "trackName": title,
                "artistName": artist,
                "plainLyrics": plain,
                "syncedLyrics": None,
            }
        ]
    ).encode("utf-8")


def _make_empty_response() -> bytes:
    """Build an empty LRCLIB search response."""
    return b"[]"


@pytest.mark.asyncio
async def test_service_success(mocker: MockerFixture) -> None:
    """Test successful lyrics lookup."""
    service = LyricsService()

    mock_response = mocker.MagicMock()
    mock_response.read.return_value = _make_lrclib_response(
        artist="Radiohead",
        title="Creep",
        plain="When you were here before...",
    )
    mock_response.__enter__ = mocker.Mock(return_value=mock_response)
    mock_response.__exit__ = mocker.Mock(return_value=False)
    mocker.patch("urllib.request.urlopen", return_value=mock_response)

    lyrics = await service.get_lyrics("Radiohead", "Creep")

    assert lyrics is not None
    assert isinstance(lyrics, Lyrics)
    assert lyrics.artist == "Radiohead"
    assert lyrics.title == "Creep"
    assert "When you were here" in lyrics.text


@pytest.mark.asyncio
async def test_service_not_found(mocker: MockerFixture) -> None:
    """Test lookup when no lyrics exist."""
    service = LyricsService()

    mock_response = mocker.MagicMock()
    mock_response.read.return_value = _make_empty_response()
    mock_response.__enter__ = mocker.Mock(return_value=mock_response)
    mock_response.__exit__ = mocker.Mock(return_value=False)
    mocker.patch("urllib.request.urlopen", return_value=mock_response)

    with pytest.raises(LyricsNotFoundError):
        await service.get_lyrics("Nonexistent", "Song")


@pytest.mark.asyncio
async def test_service_http_error(mocker: MockerFixture) -> None:
    """Test lookup when HTTP 500 occurs."""
    service = LyricsService()

    mock_err = urllib.error.HTTPError(
        "https://lrclib.net/api/search",
        500,
        "Internal Error",
        {},
        None,
    )
    mocker.patch("urllib.request.urlopen", side_effect=mock_err)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_service_network_error(
    mocker: MockerFixture,
) -> None:
    """Test lookup during a connection failure."""
    service = LyricsService()

    mock_err = urllib.error.URLError("Connection refused")
    mocker.patch("urllib.request.urlopen", side_effect=mock_err)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_service_timeout(mocker: MockerFixture) -> None:
    """Test lookup timing out."""
    service = LyricsService()

    mocker.patch(
        "urllib.request.urlopen",
        side_effect=TimeoutError("Request timed out"),
    )

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_service_invalid_json(
    mocker: MockerFixture,
) -> None:
    """Test lookup when server returns invalid JSON."""
    service = LyricsService()

    mock_response = mocker.MagicMock()
    mock_response.read.return_value = b"<html>server error</html>"
    mock_response.__enter__ = mocker.Mock(return_value=mock_response)
    mock_response.__exit__ = mocker.Mock(return_value=False)
    mocker.patch("urllib.request.urlopen", return_value=mock_response)

    with pytest.raises(LyricsError):
        await service.get_lyrics("Artist", "Song")


@pytest.mark.asyncio
async def test_service_empty_inputs() -> None:
    """Test lookup with empty inputs returns None."""
    service = LyricsService()

    assert await service.get_lyrics("   ", "Song") is None
    assert await service.get_lyrics("Artist", " ") is None


@pytest.mark.asyncio
async def test_service_retry_with_normalization(
    mocker: MockerFixture,
) -> None:
    """Test that service retries with normalized metadata.

    First call with raw metadata returns empty, second call
    with cleaned metadata succeeds.
    """
    service = LyricsService()

    call_count = 0

    def _mock_urlopen(
        req: urllib.request.Request, *, timeout: float = 5.0
    ) -> mocker.MagicMock:
        nonlocal call_count
        call_count += 1
        mock_resp = mocker.MagicMock()
        mock_resp.__enter__ = mocker.Mock(return_value=mock_resp)
        mock_resp.__exit__ = mocker.Mock(return_value=False)

        # Parse the URL to check the query
        parsed = urllib.parse.urlparse(req.full_url)
        params = urllib.parse.parse_qs(parsed.query)
        track = params.get("track_name", [""])[0]

        if "Official" in track:
            # Raw noisy title → no results
            mock_resp.read.return_value = _make_empty_response()
        else:
            # Cleaned title → success
            mock_resp.read.return_value = _make_lrclib_response(
                artist="BMTH",
                title="Drown",
                plain="What doesn't kill you...",
            )
        return mock_resp

    mocker.patch("urllib.request.urlopen", side_effect=_mock_urlopen)

    lyrics = await service.get_lyrics(
        "Bring Me The Horizon",
        "Drown (Official Music Video)",
    )

    assert lyrics is not None
    assert "kill you" in lyrics.text
    assert call_count >= 2


@pytest.mark.asyncio
async def test_service_no_retry_on_network_error(
    mocker: MockerFixture,
) -> None:
    """Test that network errors stop retries immediately.

    When connectivity fails, retrying with different metadata
    would be wasteful.
    """
    service = LyricsService()

    call_count = 0

    def _mock_urlopen(
        req: urllib.request.Request, *, timeout: float = 5.0
    ) -> mocker.MagicMock:
        nonlocal call_count
        call_count += 1
        raise urllib.error.URLError("Connection refused")

    mocker.patch("urllib.request.urlopen", side_effect=_mock_urlopen)

    with pytest.raises(LyricsNetworkError):
        await service.get_lyrics(
            "Artist",
            "Song (Official Video)",
        )

    # Should only attempt once — network error stops retries
    assert call_count == 1


@pytest.mark.asyncio
async def test_service_skips_entries_without_plain_lyrics(
    mocker: MockerFixture,
) -> None:
    """Test that entries without plainLyrics are skipped."""
    service = LyricsService()

    response = json.dumps(
        [
            {
                "id": 1,
                "trackName": "Song",
                "artistName": "Artist",
                "plainLyrics": None,
                "syncedLyrics": "[00:01] synced only",
            },
            {
                "id": 2,
                "trackName": "Song",
                "artistName": "Artist",
                "plainLyrics": "Real lyrics here.",
                "syncedLyrics": None,
            },
        ]
    ).encode("utf-8")

    mock_response = mocker.MagicMock()
    mock_response.read.return_value = response
    mock_response.__enter__ = mocker.Mock(return_value=mock_response)
    mock_response.__exit__ = mocker.Mock(return_value=False)
    mocker.patch("urllib.request.urlopen", return_value=mock_response)

    lyrics = await service.get_lyrics("Artist", "Song")

    assert lyrics is not None
    assert lyrics.text == "Real lyrics here."
