"""Small behavioral checks for label mapping and sentiment-preserving cleaning."""
import unittest
from phase1 import clean_text, rating_label, score_label


class Phase1Checks(unittest.TestCase):
    def test_rating_mapping(self):
        self.assertEqual([rating_label(r) for r in range(1, 6)],
                         ["Negative", "Negative", "Neutral", "Positive", "Positive"])
        with self.assertRaises(ValueError):
            rating_label(0)

    def test_threshold_boundaries(self):
        for threshold in [.05, .1]:
            self.assertEqual(score_label(threshold, threshold), "Positive")
            self.assertEqual(score_label(-threshold, threshold), "Negative")
            self.assertEqual(score_label(0, threshold), "Neutral")

    def test_preserve_sentiment_cues(self):
        self.assertEqual(clean_text("<p>NOT good!!!</p>  I don't like it &amp; won't buy."),
                         "NOT good!!! I don't like it & won't buy.")
        self.assertEqual(clean_text(None), "")


if __name__ == "__main__":
    unittest.main()
