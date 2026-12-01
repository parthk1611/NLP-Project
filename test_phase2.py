"""Check the held-out legacy reviews and prevent text leakage."""

import unittest

import pandas as pd
from sklearn.naive_bayes import MultinomialNB

from phase1 import rating_label
from phase2 import build_pipeline, split_reviews


class Phase2Checks(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame([
            {"source_row": i, "reviewerID": f"u{i}", "asin": f"p{i}",
             "overall": 1 + i % 5, "clean_text": f"Review body {i}",
             "label": rating_label(1 + i % 5), "word_count": 3, "length_outlier": False}
            for i in range(1, 2501)
        ])
        self.legacy = self.frame.iloc[:100].copy()
        self.legacy["source_row"] += 10000
        self.frame.loc[100:109, "clean_text"] = self.frame.loc[:9, "clean_text"].str.upper().values

    def test_legacy_reviews_are_held_out_and_text_never_crosses_split(self):
        train, test, audit = split_reviews(self.frame, self.legacy, sample_size=1000)
        self.assertEqual((len(train), len(test)), (700, 300))
        self.assertEqual(set(test.legacy_source_row.dropna()), set(self.legacy.source_row))
        self.assertEqual(audit["train_test_text_overlap"], 0)
        self.assertEqual(audit["train_test_source_overlap"], 0)
        self.assertEqual(audit["train_repeated_text_extras"], 0)
        for rating in range(1, 6):
            self.assertLessEqual(abs(train.overall.eq(rating).mean() - test.overall.eq(rating).mean()), .005)
        repeated_train, repeated_test, _ = split_reviews(self.frame, self.legacy, sample_size=1000)
        pd.testing.assert_frame_equal(train, repeated_train)
        pd.testing.assert_frame_equal(test, repeated_test)

    def test_missing_legacy_review_stops_preparation(self):
        with self.assertRaisesRegex(ValueError, "absent"):
            split_reviews(self.frame.iloc[1:], self.legacy, sample_size=1000)

    def test_validation_text_cannot_enter_fitted_vocabulary(self):
        for representation in ["tfidf", "count"]:
            pipeline = build_pipeline(representation, MultinomialNB())
            pipeline.fit(["not good", "not good", "very good", "very good"],
                         ["Negative", "Negative", "Positive", "Positive"])
            pipeline.predict(["unseenvalidationword not good"])
            vocabulary = pipeline["text"].vocabulary_
            self.assertNotIn("unseenvalidationword", vocabulary)
            self.assertIn("not good", vocabulary)


if __name__ == "__main__":
    unittest.main()
