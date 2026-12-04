"""Offline tests for catalogue artwork matching."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from audiohub_desktop.artwork_lookup import (  # noqa: E402
    build_search_url, normalize_text, select_artwork_url,
)


class ArtworkLookupTests(unittest.TestCase):
    def test_persian_arabic_letters_are_normalized(self):
        self.assertEqual(normalize_text("كليد ياقوت"), normalize_text("کلید یاقوت"))

    def test_selects_exact_track_and_upgrades_artwork_size(self):
        results = [{
            "trackName": "Midnight City",
            "artistName": "M83",
            "collectionName": "Hurry Up, We're Dreaming",
            "artworkUrl100": "https://is1-ssl.mzstatic.com/image/thumb/Music/v4/example/100x100bb.jpg",
        }]
        url = select_artwork_url(results, "Midnight City", "M83", "Hurry Up, We're Dreaming")
        self.assertEqual(url, "https://is1-ssl.mzstatic.com/image/thumb/Music/v4/example/600x600bb.jpg")

    def test_rejects_unrelated_artist(self):
        results = [{
            "trackName": "Midnight City",
            "artistName": "Someone Else",
            "collectionName": "Other Album",
            "artworkUrl600": "https://example.com/600x600bb.jpg",
        }]
        self.assertIsNone(select_artwork_url(results, "Midnight City", "M83"))

    def test_rejects_results_without_a_confident_title_match(self):
        results = [{"trackName": "City Lights", "artistName": "M83",
                    "artworkUrl600": "https://example.com/600x600bb.jpg"}]
        self.assertIsNone(select_artwork_url(results, "Midnight City", "M83"))

    def test_query_url_encodes_persian_metadata(self):
        url = build_search_url("بارون", "خواننده", "آلبوم")
        self.assertTrue(url.startswith("https://itunes.apple.com/search?term="))
        self.assertIn("%", url)
        self.assertIn("entity=song", url)

    def test_empty_title_does_not_match(self):
        self.assertIsNone(select_artwork_url([{"trackName": "Anything"}], ""))


if __name__ == "__main__":
    unittest.main()
