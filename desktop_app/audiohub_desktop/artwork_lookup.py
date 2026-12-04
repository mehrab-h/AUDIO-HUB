"""Small, dependency-free matcher for online music artwork search results.

The desktop app uses Apple's public iTunes Search API as an artwork discovery
source. This module contains only deterministic matching helpers so they can be
tested without Qt or network access.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any
from urllib.parse import quote_plus


def normalize_text(value: str) -> str:
    """Normalize Latin/Persian/Arabic metadata for robust title matching."""
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    text = text.translate(str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۀ": "ه", "ة": "ه"}))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^\w\s]+", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def _similarity(left: str, right: str) -> float:
    a, b = normalize_text(left), normalize_text(right)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    seq = SequenceMatcher(None, a, b).ratio()
    ta, tb = set(a.split()), set(b.split())
    overlap = len(ta & tb) / max(1, len(ta | tb))
    containment = len(ta & tb) / max(1, min(len(ta), len(tb)))
    return max(seq, 0.7 * overlap + 0.3 * containment)


def artwork_match_score(result: dict[str, Any], title: str, artist: str = "", album: str = "") -> float:
    """Return confidence in [0, 1] that an iTunes result is this track."""
    title_score = _similarity(title, str(result.get("trackName", "")))
    artist_score = _similarity(artist, str(result.get("artistName", ""))) if artist else 0.72
    album_score = _similarity(album, str(result.get("collectionName", ""))) if album else 0.65
    if not title:
        return 0.0
    return 0.64 * title_score + 0.26 * artist_score + 0.10 * album_score


def select_artwork_url(results: list[dict[str, Any]], title: str, artist: str = "",
                       album: str = "") -> str | None:
    """Choose a sufficiently close match; reject unrelated results."""
    if not title:
        return None
    ranked = sorted(
        ((artwork_match_score(item, title, artist, album), item) for item in results),
        key=lambda pair: pair[0], reverse=True,
    )
    if not ranked:
        return None
    score, best = ranked[0]
    title_score = _similarity(title, str(best.get("trackName", "")))
    artist_score = _similarity(artist, str(best.get("artistName", ""))) if artist else 1.0
    if title_score < 0.50 or score < (0.55 if artist else 0.68):
        return None
    if artist and artist_score < 0.25:
        return None
    url = str(best.get("artworkUrl600") or best.get("artworkUrl100") or "").strip()
    if not url.startswith("https://"):
        return None
    url = re.sub(r"/\d+x\d+bb(?=\.)", "/600x600bb", url)
    return url


def build_search_url(title: str, artist: str = "", album: str = "") -> str:
    """Build a public iTunes Search API URL from the track metadata."""
    terms = [str(part).strip() for part in (title, artist, album) if str(part or "").strip()]
    if not terms:
        raise ValueError("At least a track title is required")
    query = quote_plus(" ".join(terms))
    return f"https://itunes.apple.com/search?term={query}&media=music&entity=song&limit=25"
