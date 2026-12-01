"""Prepare All Beauty data and compare five models for Checkpoint 3."""

import argparse
from collections import defaultdict, deque
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sklearn.neural_network import MLPClassifier
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from phase1 import LABELS, SEED, column_audit, load_records, metrics, prepare, save_json

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "outputs/phase2"
EXPORT_COLUMNS = ["source_row", "reviewerID", "asin", "overall", "label", "clean_text",
                  "word_count", "length_outlier", "legacy_source_row"]


def allocate(counts, total):
    proportions = counts.reindex(range(1, 6), fill_value=0).astype(float)
    quotas = proportions / proportions.sum() * total
    result = np.floor(quotas).astype(int)
    for rating in (quotas - result).sort_values(ascending=False, kind="stable").index[:total - result.sum()]:
        result.loc[rating] += 1
    return result


def review_identity(row):
    return row["reviewerID"], row["asin"], int(row["overall"]), row["clean_text"]


def split_reviews(eligible, legacy, sample_size=10000, seed=SEED):
    """Pin the original lexicon reviews in test and exclude their text from training."""
    candidates = eligible.copy()
    candidates["text_key"] = candidates["clean_text"].str.casefold()
    matches = defaultdict(deque)
    for row in candidates.to_dict("records"):
        matches[review_identity(row)].append(row["source_row"])
    pinned_ids = []
    legacy_ids = {}
    for row in legacy.to_dict("records"):
        identity = review_identity(row)
        if not matches[identity]:
            raise ValueError("An original Phase 1 evaluation review is absent from the full dataset.")
        source_id = matches[identity].popleft()
        pinned_ids.append(source_id)
        legacy_ids[source_id] = int(row["source_row"])
    pinned = candidates.loc[candidates["source_row"].isin(pinned_ids)].copy()
    pinned["legacy_source_row"] = pinned["source_row"].map(legacy_ids)
    pool = candidates.loc[~candidates["text_key"].isin(pinned["text_key"])].copy()
    pool = pool.drop_duplicates("text_key", keep="first")
    pool["legacy_source_row"] = pd.NA
    target = allocate(candidates["overall"].value_counts(), sample_size)
    test_target = allocate(target, int(round(sample_size * .3)))
    train_parts, test_parts = [], [pinned]
    for rating in range(1, 6):
        available = pool.loc[pool["overall"].eq(rating)]
        pinned_count = int(pinned["overall"].eq(rating).sum())
        n_test = int(test_target.loc[rating]) - pinned_count
        n_train = int(target.loc[rating] - test_target.loc[rating])
        if n_test < 0 or len(available) < n_test + n_train:
            raise ValueError("The requested sample cannot preserve the legacy test set and rating proportions.")
        chosen = available.sample(n=n_test + n_train, random_state=seed + rating)
        test_parts.append(chosen.iloc[:n_test])
        train_parts.append(chosen.iloc[n_test:])
    train = pd.concat(train_parts).sample(frac=1, random_state=seed).reset_index(drop=True)
    test = pd.concat(test_parts).sample(frac=1, random_state=seed).reset_index(drop=True)
    audit = {
        "sample_rows": len(train) + len(test), "train_rows": len(train), "test_rows": len(test),
        "original_lexicon_reviews_preserved": len(pinned),
        "original_lexicon_distinct_texts": int(pinned["text_key"].nunique()),
        "train_test_text_overlap": len(set(train["text_key"]) & set(test["text_key"])),
        "train_test_source_overlap": len(set(train["source_row"]) & set(test["source_row"])),
        "train_repeated_text_extras": int(train["text_key"].duplicated().sum()),
        "test_repeated_text_extras": int(test["text_key"].duplicated().sum()),
        "train_rating_counts": {str(r): int(train["overall"].eq(r).sum()) for r in range(1, 6)},
        "test_rating_counts": {str(r): int(test["overall"].eq(r).sum()) for r in range(1, 6)},
        "sample_rating_counts": {str(r): int(target.loc[r]) for r in range(1, 6)},
        "train_label_counts": {label: int(train["label"].eq(label).sum()) for label in LABELS},
        "test_label_counts": {label: int(test["label"].eq(label).sum()) for label in LABELS},
        "test_evaluated": False,
    }
    if audit["train_test_text_overlap"] or audit["train_test_source_overlap"]:
        raise ValueError("Review leakage across training and test sets.")
    return train, test, audit


def describe_frame(frame):
    return {
        "rows": len(frame), "users": int(frame["reviewerID"].nunique()),
        "products": int(frame["asin"].nunique()),
        "rating_counts": {str(r): int(frame["overall"].eq(r).sum()) for r in range(1, 6)},
        "label_counts": {label: int(frame["overall"].map({1: "Negative", 2: "Negative", 3: "Neutral", 4: "Positive", 5: "Positive"}).eq(label).sum()) for label in LABELS},
        "word_length": {str(k): float(v) for k, v in frame["word_count"].describe().items()},
        "mean_rating": float(frame["overall"].mean()),
    }


def prepare_data(input_path, output, sample_size, seed):
    records = load_records(input_path)
    raw, eligible, fences = prepare(records)
    legacy = pd.read_csv(ROOT / "outputs/sample_predictions.csv", keep_default_na=False)
    train, test, audit = split_reviews(eligible, legacy, sample_size, seed)
    selected = pd.concat([train, test], ignore_index=True)
    products = selected.groupby("asin").agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    users = selected.groupby("reviewerID").agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    summary = {
        "raw": describe_frame(raw), "eligible": describe_frame(eligible),
        "selected": describe_frame(selected),
        "selected_reviews_per_product": {str(k): float(v) for k, v in products["reviews"].describe().items()},
        "selected_reviews_per_user": {str(k): float(v) for k, v in users["reviews"].describe().items()},
        "exact_duplicate_extras": int(raw["exact_duplicate"].sum()),
        "empty_text_raw": int(raw["clean_text"].eq("").sum()),
        "empty_text_after_dedup": int((~raw["exact_duplicate"] & raw["clean_text"].eq("")).sum()),
        "invalid_ratings": int((~raw["valid_rating"]).sum()),
        "eligible_normalized_text_duplicate_extras": int(eligible["clean_text"].str.casefold().duplicated().sum()),
        "length_fences": fences, "eligible_length_outliers_retained": int(eligible["length_outlier"].sum()),
        "selected_length_outliers_retained": int(selected["length_outlier"].sum()),
        "source_url": "http://jmcauley.ucsd.edu/data/amazon_v2/categoryFiles/All_Beauty.json.gz",
        "source_page": "https://nijianmo.github.io/amazon/index.html",
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "seed": seed, "split": audit,
        "selection_method": f"Rating-proportional {sample_size:,}-review sample; preserve original {len(legacy):,} lexicon reviews in the 30% test set; sample remaining rows within ratings. New rows use one representative per case-folded cleaned body; all legacy body matches are excluded from training.",
    }
    output.mkdir(parents=True, exist_ok=True)
    train[EXPORT_COLUMNS].to_csv(output / "train_reviews.csv", index=False)
    test[EXPORT_COLUMNS].to_csv(output / "test_reviews_locked.csv", index=False)
    save_json(output / "data_summary.json", summary)
    save_json(output / "column_audit.json", column_audit(records))
    selected_audit = column_audit([records[int(i) - 1] for i in selected["source_row"]])
    save_json(output / "selected_column_audit.json", selected_audit)
    pd.DataFrame(selected_audit).to_csv(output / "selected_column_audit.csv", index=False)
    products.sort_values("reviews", ascending=False).to_csv(output / "product_statistics.csv")
    users.sort_values("reviews", ascending=False).to_csv(output / "user_statistics.csv")
    selected.groupby("overall")["word_count"].describe().to_csv(output / "length_by_rating.csv")
    rows = []
    for split, frame in [("training", train), ("locked_test", test)]:
        for rating in range(1, 6):
            rows.append({"split": split, "rating": rating, "count": int(frame["overall"].eq(rating).sum()),
                         "share": float(frame["overall"].eq(rating).mean())})
    pd.DataFrame(rows).to_csv(output / "split_distribution.csv", index=False)
    print(json.dumps({"full_raw": len(raw), "eligible": len(eligible), **audit}, indent=2), flush=True)


def build_pipeline(representation, estimator):
    settings = dict(ngram_range=(1, 2), min_df=2, max_features=5000, lowercase=True,
                    stop_words=None, token_pattern=r"(?u)\b\w[\w']*\b")
    vectorizer = TfidfVectorizer(sublinear_tf=True, **settings) if representation == "tfidf" else CountVectorizer(**settings)
    return Pipeline([("text", vectorizer), ("model", estimator)])


def model_candidates(seed):
    return {
        "Logistic Regression": [("C", c, LogisticRegression(C=c, max_iter=1000, random_state=seed)) for c in [.5, 2.0]],
        "SVM": [("C", c, LinearSVC(C=c, max_iter=5000, random_state=seed)) for c in [.5, 2.0]],
        "Naive Bayes": [("alpha", a, MultinomialNB(alpha=a)) for a in [.1, 1.0]],
        "Gradient Boosting": [("n_estimators", n, GradientBoostingClassifier(n_estimators=n, max_depth=2, random_state=seed)) for n in [50, 100]],
        "MLP": [("alpha", a, MLPClassifier(hidden_layer_sizes=(64,), alpha=a, max_iter=200,
                    early_stopping=False, random_state=seed)) for a in [.0001, .01]],
    }


def train_models(output, representation, seed):
    train = pd.read_csv(output / "train_reviews.csv", keep_default_na=False)
    x, y = train["clean_text"], train["label"]
    folds = list(StratifiedKFold(n_splits=3, shuffle=True, random_state=seed).split(x, train["overall"]))
    scores, comparisons, chosen_settings = [], [], {}
    predictions = train[["source_row", "overall", "label"]].copy()
    model_dir = output / "models"
    model_dir.mkdir(exist_ok=True)
    fold_audit = []
    for fold, (fit, valid) in enumerate(folds, 1):
        predictions.loc[valid, "validation_fold"] = fold
        fold_audit.append({"fold": fold, "fit_rows": len(fit), "validation_rows": len(valid),
                           "text_overlap": len(set(x.iloc[fit].str.casefold()) & set(x.iloc[valid].str.casefold()))})
    for name, candidates in model_candidates(seed).items():
        best_score, best_predictions, best_estimator = -1, None, None
        for parameter, value, estimator in candidates:
            oof = np.empty(len(train), dtype=object)
            fold_scores, convergence_messages = [], []
            started = time.perf_counter()
            for fold, (fit, valid) in enumerate(folds, 1):
                pipeline = build_pipeline(representation, clone(estimator))
                weights = compute_sample_weight("balanced", y.iloc[fit])
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always", ConvergenceWarning)
                    pipeline.fit(x.iloc[fit], y.iloc[fit], model__sample_weight=weights)
                convergence_messages.extend(str(w.message) for w in caught if issubclass(w.category, ConvergenceWarning))
                oof[valid] = pipeline.predict(x.iloc[valid])
                fold_scores.append(metrics(y.iloc[valid], oof[valid])["report"]["macro avg"]["f1-score"])
            result = metrics(y, oof)
            score = result["report"]["macro avg"]["f1-score"]
            elapsed = time.perf_counter() - started
            scores.append({"model": name, "parameter": parameter, "value": value,
                           "mean_fold_macro_f1": float(np.mean(fold_scores)),
                           "std_fold_macro_f1": float(np.std(fold_scores)), "pooled_macro_f1": score,
                           "seconds": elapsed, "convergence_warnings": len(convergence_messages)})
            print(f"{name}: {parameter}={value}, mean validation macro F1={np.mean(fold_scores):.4f}, {elapsed:.1f}s, warnings={len(convergence_messages)}", flush=True)
            if np.mean(fold_scores) > best_score:
                best_score, best_predictions, best_estimator = float(np.mean(fold_scores)), oof.copy(), clone(estimator)
                chosen_settings[name] = {"parameter": parameter, "value": value,
                                         "convergence_warnings": convergence_messages,
                                         "mean_fold_macro_f1": best_score, "std_fold_macro_f1": float(np.std(fold_scores))}
        predictions[name] = best_predictions
        result = metrics(y, best_predictions)
        save_json(output / f"{name.lower().replace(' ', '_')}_validation_metrics.json", result)
        pd.DataFrame(result["confusion_matrix"], index=LABELS, columns=LABELS).to_csv(
            output / f"{name.lower().replace(' ', '_')}_validation_confusion_matrix.csv", index_label="actual")
        macro = result["report"]["macro avg"]
        comparisons.append({"model": name, "accuracy": result["accuracy"], "macro_precision": macro["precision"],
                            "macro_recall": macro["recall"], "macro_f1": macro["f1-score"],
                            "mean_fold_macro_f1": best_score, "selected_for_final_training": False})
        chosen_settings[name]["estimator"] = best_estimator
        pd.DataFrame(scores).to_csv(output / "tuning_results.csv", index=False)
    comparisons.sort(key=lambda row: row["mean_fold_macro_f1"], reverse=True)
    refit_warnings = {}
    for row in comparisons[:2]:
        row["selected_for_final_training"] = True
        name = row["model"]
        pipeline = build_pipeline(representation, chosen_settings[name]["estimator"])
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            pipeline.fit(x, y, model__sample_weight=compute_sample_weight("balanced", y))
        refit_warnings[name] = [str(w.message) for w in caught if issubclass(w.category, ConvergenceWarning)]
        joblib.dump(pipeline, model_dir / f"{name.lower().replace(' ', '_')}.joblib")
    baseline_predictions = np.empty(len(train), dtype=object)
    for fit, valid in folds:
        dummy = DummyClassifier(strategy="most_frequent").fit(np.zeros((len(fit), 1)), y.iloc[fit])
        baseline_predictions[valid] = dummy.predict(np.zeros((len(valid), 1)))
    baseline = metrics(y, baseline_predictions)
    save_json(output / "majority_validation_metrics.json", baseline)
    predictions.to_csv(output / "validation_predictions.csv", index=False)
    pd.DataFrame(comparisons).to_csv(output / "model_comparison.csv", index=False)
    for settings in chosen_settings.values():
        del settings["estimator"]
    manifest = {"representation": representation, "seed": seed, "training_rows": len(train),
                "training_csv_sha256": hashlib.sha256((output / "train_reviews.csv").read_bytes()).hexdigest(),
                "locked_test_csv_sha256": hashlib.sha256((output / "test_reviews_locked.csv").read_bytes()).hexdigest(),
                "validation": "3-fold cross-validation within the 70% training portion; folds stratified by original star rating",
                "selection_metric": "mean fold macro F1; pooled out-of-fold metrics are descriptive after tuning, not an unbiased final test estimate",
                "sample_weights": "balanced, calculated separately from the fitting labels within each fold; no oversampling or undersampling",
                "vectorizer": build_pipeline(representation, DummyClassifier())["text"].get_params(),
                "fold_audit": fold_audit, "chosen_settings": chosen_settings,
                "selected_models": [row["model"] for row in comparisons[:2]],
                "refit_convergence_warnings": refit_warnings, "test_evaluated": False,
                "packages": {name: importlib.metadata.version(name) for name in ["scikit-learn", "pandas", "numpy", "joblib"]}}
    manifest["vectorizer"]["dtype"] = str(manifest["vectorizer"]["dtype"])
    save_json(output / "model_manifest.json", manifest)
    print(pd.DataFrame(comparisons).to_string(index=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/raw/All_Beauty.json.gz")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--sample-size", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--train-only", action="store_true")
    parser.add_argument("--representation", choices=["tfidf", "count"])
    args = parser.parse_args()
    if args.sample_size < 2000:
        parser.error("Phase 2 requires at least 2,000 reviews.")
    if not args.prepare_only and not args.representation:
        parser.error("Choose --representation tfidf or count before training.")
    with threadpool_limits(limits=1):
        if not args.train_only:
            prepare_data(args.input, args.output, args.sample_size, args.seed)
        if not args.prepare_only:
            train_models(args.output, args.representation, args.seed)
