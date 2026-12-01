"""Check exported Section 1 findings against the raw file and existing cleaned rows."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/exploration"
input_path = ROOT / "data/raw/All_Beauty_5.json.gz"
summary = json.loads((OUT / "exploration_summary.json").read_text())
with gzip.open(input_path, "rt", encoding="utf-8") as stream:
    records = [json.loads(line) for line in stream if line.strip()]

assert hashlib.sha256(input_path.read_bytes()).hexdigest() == summary["input_sha256"]
assert len(records) == summary["raw"]["records"] == 5269
unique_records = {json.dumps(row, sort_keys=True, ensure_ascii=False) for row in records}
assert len(unique_records) == summary["after_exact_dedup"]["records"]
assert len(records) - len(unique_records) == summary["duplicates"]["exact_extra_records"]
ratings = Counter(int(row["overall"]) for row in records)
assert dict(ratings) == {int(k): v for k, v in summary["raw"]["rating_counts"].items()}

eligible = pd.read_csv(ROOT / "outputs/cleaned_reviews.csv")
assert len(eligible) == summary["eligible"]["records"] == 4238
assert eligible.source_row.is_unique
assert not eligible.clean_text.isna().any()
assert int(eligible.word_count.min()) == 1
assert int(eligible.word_count.max()) == 962
assert np.isclose(eligible.word_count.mean(), summary["eligible"]["words"]["mean"])
assert np.isclose(eligible.overall.mean(), summary["eligible"]["mean_rating"])
assert (eligible.word_count > summary["length_outlier_fence"]["upper_fence"]).sum() == summary["length_outliers"]
for row in eligible.itertuples(index=False):
    source = records[row.source_row - 1]
    assert row.asin == source["asin"] and row.reviewerID == source["reviewerID"]
    assert row.overall == source["overall"]
    assert row.word_count == len(row.clean_text.split())

for version in ["raw", "eligible"]:
    for entity in ["product", "user"]:
        frequency = pd.read_csv(OUT / f"{version}_{entity}_frequency.csv")
        assert frequency.number_of_entities.sum() == summary[version]["products" if entity == "product" else "users"]
        assert (frequency.reviews_per_entity * frequency.number_of_entities).sum() == summary[version]["records"]

products = pd.read_csv(OUT / "product_statistics.csv")
users = pd.read_csv(OUT / "user_statistics.csv")
years = pd.read_csv(OUT / "year_statistics.csv")
length_rating = pd.read_csv(OUT / "length_by_rating.csv")
assert products.reviews.sum() == users.reviews.sum() == years.reviews.sum() == length_rating.reviews.sum() == len(eligible)
assert np.isclose(products.reviews.head(10).sum() / len(eligible), summary["eligible"]["top10_product_share"])
assert (products.reviews < 5).sum() == summary["eligible"]["products_below_five"]
groups = pd.read_csv(OUT / "repeated_review_groups.csv")
assert groups.records.sum() == len(eligible)
assert (groups.products > 1).sum() == summary["duplicates"]["cross_product_user_rating_text_groups"]
assert groups.loc[groups.products > 1, "records"].sum() == summary["duplicates"]["records_in_cross_product_groups"]
assert len(eligible) - len(groups) == summary["duplicates"]["same_user_rating_text_extra_records"]
audit = json.loads((OUT / "column_audit.json").read_text())
assert {row["column"] for row in audit} == set().union(*(row.keys() for row in records))
for row in audit:
    assert row["missing"] == sum(record.get(row["column"]) is None for record in records)
assert len(list((OUT / "figures").glob("*.png"))) == 8
assert all(p.stat().st_size > 1000 for p in (OUT / "figures").glob("*.png"))
print("PASS: source checksum; record and rating counts; row provenance and lengths; frequency totals; duplicate groups; column audit; eight charts")

if "--checkpoint" in sys.argv:
    import joblib
    from sklearn.metrics import accuracy_score, f1_score

    phase2 = ROOT / "outputs/phase2"
    data = json.loads((phase2 / "data_summary.json").read_text())
    model = json.loads((phase2 / "model_manifest.json").read_text())
    train = pd.read_csv(phase2 / "train_reviews.csv", keep_default_na=False)
    test = pd.read_csv(phase2 / "test_reviews_locked.csv", keep_default_na=False)
    legacy = pd.read_csv(ROOT / "outputs/sample_predictions.csv", keep_default_na=False)
    with gzip.open(ROOT / "data/raw/All_Beauty.json.gz", "rt", encoding="utf-8") as stream:
        full = [json.loads(line) for line in stream if line.strip()]
    assert len(full) == data["raw"]["rows"] == 371345
    assert hashlib.sha256((ROOT / "data/raw/All_Beauty.json.gz").read_bytes()).hexdigest() == data["input_sha256"]
    assert hashlib.sha256((phase2 / "train_reviews.csv").read_bytes()).hexdigest() == model["training_csv_sha256"]
    assert hashlib.sha256((phase2 / "test_reviews_locked.csv").read_bytes()).hexdigest() == model["locked_test_csv_sha256"]
    assert len(train) == 7000 and len(test) == 3000
    selected_audit = json.loads((phase2 / "selected_column_audit.json").read_text())
    assert len(selected_audit) == 12
    assert all(row["missing"] == 0 for row in selected_audit if row["column"] in ["reviewText", "overall"])
    assert pd.read_csv(phase2 / "product_statistics.csv").reviews.sum() == 10000
    assert pd.read_csv(phase2 / "user_statistics.csv").reviews.sum() == 10000
    assert not set(train.source_row) & set(test.source_row)
    assert not set(train.clean_text.str.casefold()) & set(test.clean_text.str.casefold())
    assert train.clean_text.str.casefold().is_unique
    for frame in [train, test]:
        assert frame.source_row.is_unique
        for row in frame.itertuples(index=False):
            original = full[row.source_row - 1]
            assert (row.reviewerID, row.asin, row.overall) == (original["reviewerID"], original["asin"], original["overall"])
            assert row.word_count == len(row.clean_text.split())
        for rating in range(1, 6):
            assert abs(frame.overall.eq(rating).mean() - data['selected']['rating_counts'][str(rating)] / 10000) < .001
    pinned = test.loc[test.legacy_source_row.ne("")].copy()
    pinned["legacy_source_row"] = pinned.legacy_source_row.astype(float).astype(int)
    matched = pinned.merge(legacy, left_on="legacy_source_row", right_on="source_row", suffixes=("_full", "_legacy"))
    assert len(matched) == len(legacy) == 1000
    for column in ["reviewerID", "asin", "overall", "label", "clean_text"]:
        assert matched[column + "_full"].equals(matched[column + "_legacy"])
    predictions = pd.read_csv(phase2 / "validation_predictions.csv")
    assert predictions.source_row.tolist() == train.source_row.tolist()
    assert set(predictions.validation_fold) == {1, 2, 3}
    comparison = pd.read_csv(phase2 / "model_comparison.csv")
    assert len(comparison) == 5
    for row in comparison.itertuples(index=False):
        assert np.isclose(accuracy_score(predictions.label, predictions[row.model]), row.accuracy)
        assert np.isclose(f1_score(predictions.label, predictions[row.model], average="macro"), row.macro_f1)
        fold_scores = [f1_score(group.label, group[row.model], average="macro") for _, group in predictions.groupby("validation_fold")]
        assert np.isclose(np.mean(fold_scores), row.mean_fold_macro_f1)
        result = json.loads((phase2 / f"{row.model.lower().replace(' ', '_')}_validation_metrics.json").read_text())
        assert sum(map(sum, result["confusion_matrix"])) == len(train)
    expected = comparison.sort_values("mean_fold_macro_f1", ascending=False).head(2).model.tolist()
    assert model["selected_models"] == expected
    for name in expected:
        pipeline = joblib.load(phase2 / "models" / f"{name.lower().replace(' ', '_')}.joblib")
        assert set(pipeline.predict(train.clean_text.head(5))).issubset({"Negative", "Neutral", "Positive"})
    assert all(fold["text_overlap"] == 0 for fold in model["fold_audit"])
    assert not model["test_evaluated"] and not data["split"]["test_evaluated"]
    print("PASS: full-file provenance; 70/30 rating proportions; all 1,000 legacy reviews held out; no text leakage; five validation rankings and matrices; two loadable fitted pipelines; test remains unscored")
