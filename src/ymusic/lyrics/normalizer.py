"""Metadata normalization for lyrics lookups.

Cleans YouTube-style metadata (artist, title) to improve lyrics
retrieval accuracy by removing common noise patterns.
"""

import re

# Patterns to strip from YouTube titles (case-insensitive).
# Order matters: longer patterns first to avoid partial matches.
_TITLE_NOISE_PATTERNS: list[str] = [
    r"official\s+music\s+video",
    r"official\s+lyric\s+video",
    r"official\s+video",
    r"official\s+audio",
    r"lyric\s+video",
    r"music\s+video",
    r"official",
    r"visuali[sz]er",
    r"remastered(?:\s+\d{4})?",
    r"lyrics?",
    r"audio",
    r"video",
    r"\bmv\b",
    r"\bhd\b",
    r"\b4k\b",
    r"\b(?:720|1080|2160)p\b",
]

# Compiled regex for removing bracketed content: (...), [...], {...}
_BRACKETS_RE = re.compile(r"[\(\[\{][^)\]\}]*[\)\]\}]")

# Compiled regex for removing feat/ft patterns from titles
_FEAT_RE = re.compile(
    r"\s*(?:feat\.?|ft\.?|featuring)\s+.+",
    re.IGNORECASE,
)

# Compiled regex for collapsing whitespace
_WHITESPACE_RE = re.compile(r"\s+")

# Compiled noise pattern (built once at import)
_NOISE_RE = re.compile(
    "|".join(_TITLE_NOISE_PATTERNS),
    re.IGNORECASE,
)

# Common separator between artist and title in YouTube titles
_SEPARATOR_RE = re.compile(r"\s*[-\u2013\u2014|]\s*")


def normalize_title(raw_title: str) -> str:
    """Remove YouTube noise from a song title.

    Strips bracketed content, noise keywords, and feat/ft credits
    to produce a clean song title suitable for lyrics lookup.

    Args:
        raw_title: The raw title string (e.g. from YouTube metadata).

    Returns:
        A cleaned title string.
    """
    cleaned = raw_title

    # Remove content inside brackets: (...), [...], {...}
    cleaned = _BRACKETS_RE.sub(" ", cleaned)

    # Remove noise keywords
    cleaned = _NOISE_RE.sub(" ", cleaned)

    # Remove feat/ft credits
    cleaned = _FEAT_RE.sub("", cleaned)

    # Collapse whitespace and strip
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    # Remove trailing punctuation artifacts
    cleaned = cleaned.strip("-\u2013\u2014|:,.")

    return cleaned.strip()


def normalize_artist(raw_artist: str) -> str:
    """Clean an artist name for lyrics lookup.

    Handles common formatting issues such as multiple artists
    separated by commas, ampersands, or 'x'/'X' collaborations.
    Returns only the primary (first) artist.

    Args:
        raw_artist: The raw artist string.

    Returns:
        A cleaned primary artist name.
    """
    cleaned = raw_artist.strip()

    # Remove content inside brackets
    cleaned = _BRACKETS_RE.sub(" ", cleaned)

    # Remove "VEVO", "Topic" suffixes common in YouTube channels
    cleaned = re.sub(r"\s*[-\u2013\u2014]\s*Topic$", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"VEVO$", "", cleaned, flags=re.IGNORECASE)

    # Split on common multi-artist separators and take the first
    # Order matters: check longer patterns first
    parts = re.split(r"\s*(?:,|&|;|\bx\b|\bX\b|\band\b)\s*", cleaned)
    if parts:
        cleaned = parts[0].strip()

    # Collapse whitespace
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    return cleaned


def build_lookup_variants(
    artist: str,
    title: str,
) -> list[tuple[str, str]]:
    """Generate progressively cleaned (artist, title) pairs for retry.

    Returns a list of unique (artist, title) tuples ordered from most
    specific to most aggressively cleaned. Duplicate pairs are removed.

    Args:
        artist: The raw artist name.
        title: The raw song title.

    Returns:
        A list of (artist, title) tuples to try in order.
    """
    seen: set[tuple[str, str]] = set()
    variants: list[tuple[str, str]] = []

    def _add(a: str, t: str) -> None:
        pair = (a.strip(), t.strip())
        if pair[0] and pair[1] and pair not in seen:
            seen.add(pair)
            variants.append(pair)

    # 1. Original values (trimmed)
    _add(artist, title)

    # 2. Normalized title only
    clean_title = normalize_title(title)
    _add(artist, clean_title)

    # 3. Normalized artist + normalized title
    clean_artist = normalize_artist(artist)
    _add(clean_artist, clean_title)

    # 4. Try splitting "Artist - Title" from raw title if separator found
    for raw in (title, clean_title):
        match = _SEPARATOR_RE.search(raw)
        if match:
            left = raw[: match.start()].strip()
            right = raw[match.end() :].strip()
            if left and right:
                # Try left=artist, right=title
                _add(left, right)
                _add(normalize_artist(left), normalize_title(right))

    # 5. Normalized artist only (with original title)
    _add(clean_artist, title)

    return variants
