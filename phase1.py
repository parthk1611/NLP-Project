"""COMP262 Team 2 Phase 1: reproducible All Beauty lexicon evaluation.

Run: python phase1.py
Raw input is never modified. All sample IDs are one-based source line numbers.
"""

import argparse
from collections import Counter
import gzip
import hashlib
import html
import importlib.metadata
import json
from pathlib import Path
import re
import platform
import unicodedata

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

ROOT = Path(__file__).resolve().parent
LABELS = ["Negative", "Neutral", "Positive"]
COLORS = ["#A54350", "#8B806F", "#477A68"]
SEED = 262


def clean_text(value):
    """Remove markup and normalize spacing while retaining sentiment cues."""
    if not isinstance(value, str):
        return ""
    value = html.unescape(value)
    value = re.sub(r"<[^>]+>", " ", value)
    value = unicodedata.normalize("NFC", value)
    return re.sub(r"\s+", " ", value).strip()


def rating_label(rating):
    if rating in (1, 2):
        return "Negative"
    if rating == 3:
        return "Neutral"
    if rating in (4, 5):
        return "Positive"
    raise ValueError(f"Invalid Amazon rating: {rating}")


def score_label(score, threshold):
    """Both cutoffs are inclusive; the open interval is neutral."""
    if score >= threshold:
        return "Positive"
    if score <= -threshold:
        return "Negative"
    return "Neutral"


def load_records(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    if not records:
        raise ValueError("The input file has no records.")
    for required in ["reviewText", "overall", "reviewerID", "asin"]:
        if not any(required in record for record in records):
            raise ValueError(f"Missing required column: {required}")
    return records


def prepare(records):
    """Flag exact full-record duplicates and preserve one copy of each."""
    frame = pd.DataFrame(records)
    frame.insert(0, "source_row", np.arange(1, len(frame) + 1))
    keys = [json.dumps(row, sort_keys=True, ensure_ascii=False) for row in records]
    frame["exact_duplicate"] = pd.Series(keys).duplicated()
    frame["clean_text"] = frame["reviewText"].map(clean_text)
    frame["valid_rating"] = frame["overall"].isin([1, 2, 3, 4, 5])
    frame["word_count"] = frame["clean_text"].str.split().str.len()
    frame["character_count"] = frame["clean_text"].str.len()
    frame["date"] = pd.to_datetime(frame["unixReviewTime"], unit="s", errors="coerce", utc=True)
    eligible = frame.loc[~frame["exact_duplicate"] & frame["valid_rating"] & frame["clean_text"].ne("")].copy()
    eligible["label"] = eligible["overall"].map(rating_label)
    q1, q3 = eligible["word_count"].quantile([0.25, 0.75])
    upper = q3 + 1.5 * (q3 - q1)
    eligible["length_outlier"] = eligible["word_count"] > upper
    return frame, eligible, {"q1": float(q1), "q3": float(q3), "upper_fence": float(upper)}


def describe(series):
    return {str(k): float(v) for k, v in series.describe(percentiles=[.25, .5, .75, .95, .99]).items()}


def column_audit(records):
    rows = []
    for column in sorted(set().union(*(row.keys() for row in records))):
        values = [row.get(column) for row in records]
        available = [v for v in values if v is not None]
        counter = Counter(json.dumps(v, sort_keys=True, ensure_ascii=False) for v in available)
        rows.append({
            "column": column, "missing": len(values) - len(available),
            "missing_percent": round(100 * (len(values) - len(available)) / len(values), 3),
            "unique_nonmissing": len(counter),
            "types": dict(Counter(type(v).__name__ for v in available)),
            "top_values": [{"value": json.loads(k), "count": n} for k, n in counter.most_common(5)],
        })
    return rows


def metrics(truth, predictions):
    report = classification_report(truth, predictions, labels=LABELS, output_dict=True, zero_division=0)
    return {"accuracy": float(accuracy_score(truth, predictions)), "report": report,
            "confusion_matrix": confusion_matrix(truth, predictions, labels=LABELS).tolist()}


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def make_figures(raw, eligible, sample, model_metrics, output):
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white", "axes.titleweight": "bold"})
    def finish(fig, name):
        fig.tight_layout()
        fig.savefig(output / f"{name}.png", dpi=180, bbox_inches="tight")
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    for ax, frame, title in zip(axes, [raw, eligible], ["Raw subset", "Eligible unique records"]):
        counts = frame["overall"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
        ax.bar(counts.index.astype(int).astype(str), counts, color=[COLORS[0], COLORS[0], COLORS[1], COLORS[2], COLORS[2]])
        for i, n in enumerate(counts):
            ax.text(i, n, str(n), ha="center", va="bottom", fontsize=10)
        ax.set(title=title, xlabel="Star rating", ylabel="Review count", ylim=(0, max(counts) * 1.15))
    finish(fig, "ratings")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    for ax, column, title in zip(axes, ["asin", "reviewerID"], ["Reviews per product", "Reviews per user"]):
        counts = eligible.groupby(column).size()
        ax.hist(counts, bins=25, color=COLORS[2], edgecolor="white")
        ax.set(title=title, xlabel="Number of eligible reviews", ylabel="Number of products" if column == "asin" else "Number of users")
        ax.set_yscale("log")
    finish(fig, "entity_distributions")

    fig, ax = plt.subplots(figsize=(10.6, 3.6))
    counts = eligible.groupby("asin").size().sort_values(ascending=False).head(10)
    ax.barh(counts.index[::-1], counts.values[::-1], color=COLORS[2])
    ax.set(title="Ten most reviewed products after cleaning", xlabel="Review count")
    finish(fig, "top_products")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    axes[0].hist(eligible["word_count"], bins=45, color=COLORS[2], edgecolor="white")
    axes[0].set(title="Review lengths", xlabel="Whitespace-separated words", ylabel="Review count", yscale="log")
    groups = [eligible.loc[eligible["label"] == label, "word_count"] for label in LABELS]
    axes[1].boxplot(groups, tick_labels=LABELS, showfliers=False)
    axes[1].set(title="Length by rating label", ylabel="Words (outliers omitted from plot)")
    finish(fig, "lengths")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    years = eligible["date"].dt.year.value_counts().sort_index()
    axes[0].bar(years.index.astype(int).astype(str), years, color=COLORS[2])
    axes[0].tick_params(axis="x", labelrotation=60)
    axes[0].set(title="Reviews by year", ylabel="Review count")
    cross = pd.crosstab(eligible["verified"], eligible["label"], normalize="index").reindex(columns=LABELS, fill_value=0)
    cross.plot.bar(stacked=True, ax=axes[1], color=COLORS, rot=0)
    axes[1].set(title="Rating sentiment by verified purchase", xlabel="Verified purchase", ylabel="Share of reviews")
    axes[1].legend(fontsize=9, loc="lower left")
    finish(fig, "time_verified")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    vote = pd.to_numeric(eligible["vote"].astype("string").str.replace(",", "", regex=False), errors="coerce").dropna()
    axes[0].hist(vote, bins=20, color=COLORS[2], edgecolor="white")
    axes[0].set(title="Helpfulness votes when recorded", xlabel="Vote count", ylabel="Review count", yscale="log")
    styles = Counter(k.strip().rstrip(":") for v in eligible["style"].dropna() for k in v)
    axes[1].barh(list(styles), list(styles.values()), color=COLORS[2])
    axes[1].set(title="Variant fields present in style", xlabel="Review count")
    finish(fig, "votes_style")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    for ax, name in zip(axes, ["VADER", "TextBlob"]):
        matrix = np.array(model_metrics[name]["confusion_matrix"])
        ax.imshow(matrix, cmap="Greens")
        for (i, j), value in np.ndenumerate(matrix):
            ax.text(j, i, str(value), ha="center", va="center", color="white" if value > matrix.max()/2 else "black", fontsize=14)
        ax.set(xticks=range(3), yticks=range(3), xticklabels=LABELS, yticklabels=LABELS,
               title=name, xlabel="Predicted sentiment", ylabel="Rating label")
    finish(fig, "confusion_matrices")

    fig, ax = plt.subplots(figsize=(10.6, 3.6))
    names = list(model_metrics)
    x = np.arange(len(names))
    ax.bar(x - .17, [model_metrics[n]["accuracy"] for n in names], .34, label="Accuracy", color=COLORS[2])
    ax.bar(x + .17, [model_metrics[n]["report"]["macro avg"]["f1-score"] for n in names], .34, label="Macro F1", color=COLORS[0])
    ax.set(xticks=x, xticklabels=names, ylim=(0, 1), title="Same 1,000 reviews for every method", ylabel="Score")
    ax.legend()
    finish(fig, "model_comparison")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.8))
    for ax, column, title, threshold in zip(axes, ["vader_compound", "textblob_polarity"], ["VADER compound", "TextBlob polarity"], [.05, .1]):
        for label, color in zip(LABELS, COLORS):
            ax.hist(sample.loc[sample["label"] == label, column], bins=25, alpha=.65, color=color, label=label)
        ax.axvline(-threshold, linestyle="--", color="black")
        ax.axvline(threshold, linestyle="--", color="black")
        ax.set(title=title, xlabel="Score", ylabel="Count", yscale="log")
    axes[1].legend(fontsize=9)
    finish(fig, "score_distributions")


def run(input_path, output, sample_size, seed):
    output.mkdir(parents=True, exist_ok=True)
    figures = output / "figures"
    figures.mkdir(exist_ok=True)
    records = load_records(input_path)
    raw, eligible, fences = prepare(records)
    if sample_size != 1000:
        raise ValueError("Phase 1 requires exactly 1,000 reviews.")
    if len(eligible) < sample_size:
        raise ValueError(f"Only {len(eligible)} eligible reviews; 1,000 are required.")
    sample = eligible.sample(n=sample_size, random_state=seed).copy()
    vader = SentimentIntensityAnalyzer()
    vader_scores = sample["clean_text"].map(vader.polarity_scores)
    for field in ["compound", "pos", "neu", "neg"]:
        sample[f"vader_{field}"] = vader_scores.map(lambda score: score[field])
    # TextBlob's default PatternAnalyzer is lexicon-based and needs no corpus download.
    blob_scores = sample["clean_text"].map(lambda text: TextBlob(text).sentiment)
    sample["textblob_polarity"] = blob_scores.map(lambda score: score.polarity)
    sample["textblob_subjectivity"] = blob_scores.map(lambda score: score.subjectivity)
    sample["vader_prediction"] = sample["vader_compound"].map(lambda x: score_label(x, .05))
    sample["textblob_prediction"] = sample["textblob_polarity"].map(lambda x: score_label(x, .1))
    majority = eligible["label"].mode().iloc[0]
    all_metrics = {
        "VADER": metrics(sample["label"], sample["vader_prediction"]),
        "TextBlob": metrics(sample["label"], sample["textblob_prediction"]),
        "Majority baseline": metrics(sample["label"], [majority] * sample_size),
    }
    raw_audit = column_audit(records)
    # CSV includes types and top values as JSON so nested fields remain inspectable.
    pd.DataFrame(raw_audit).to_csv(output / "column_audit.csv", index=False)
    export_cols = ["source_row", "reviewerID", "asin", "overall", "label", "clean_text", "word_count", "length_outlier",
                   "vader_compound", "vader_pos", "vader_neu", "vader_neg", "vader_prediction",
                   "textblob_polarity", "textblob_subjectivity", "textblob_prediction"]
    sample[export_cols].to_csv(output / "sample_predictions.csv", index=False)
    eligible[["source_row", "reviewerID", "asin", "overall", "label", "clean_text", "word_count", "length_outlier"]].to_csv(output / "cleaned_reviews.csv", index=False)
    raw[["source_row", "exact_duplicate", "valid_rating", "word_count"]].assign(empty_text=raw["clean_text"].eq("")).to_csv(output / "row_audit.csv", index=False)
    for name, result in all_metrics.items():
        pd.DataFrame(result["confusion_matrix"], index=LABELS, columns=LABELS).to_csv(output / f"{name.lower().replace(' ', '_')}_confusion_matrix.csv", index_label="actual")
    comparison = []
    for name, result in all_metrics.items():
        macro, weighted = result["report"]["macro avg"], result["report"]["weighted avg"]
        comparison.append({"model": name, "accuracy": result["accuracy"], "macro_precision": macro["precision"],
                           "macro_recall": macro["recall"], "macro_f1": macro["f1-score"], "weighted_f1": weighted["f1-score"]})
    pd.DataFrame(comparison).to_csv(output / "model_comparison.csv", index=False)
    per_class = [{"model": name, "class": label, **result["report"][label]} for name, result in all_metrics.items() for label in LABELS]
    pd.DataFrame(per_class).to_csv(output / "per_class_metrics.csv", index=False)
    errors = sample.loc[(sample["vader_prediction"] != sample["label"]) | (sample["textblob_prediction"] != sample["label"])]
    errors[export_cols].to_csv(output / "error_cases.csv", index=False)
    products = eligible.groupby("asin").agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"), mean_words=("word_count", "mean"))
    products.sort_values("reviews", ascending=False).to_csv(output / "product_statistics.csv")
    users = eligible.groupby("reviewerID").agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    users.sort_values("reviews", ascending=False).to_csv(output / "user_statistics.csv")
    years = eligible.groupby(eligible["date"].dt.year).agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    years.to_csv(output / "year_statistics.csv", index_label="year")
    valid_votes = pd.to_numeric(eligible["vote"].astype("string").str.replace(",", "", regex=False), errors="coerce")
    normalized_text = eligible["clean_text"].str.casefold()
    image_present = eligible["image"].map(lambda x: isinstance(x, list) and len(x) > 0)
    style_keys = Counter(k.strip().rstrip(":") for v in eligible["style"].dropna() for k in v)
    parsed_dates = pd.to_datetime(raw["reviewTime"], format="%m %d, %Y", errors="coerce", utc=True)
    summary = {
        "raw_rows": len(raw), "eligible_rows": len(eligible), "exact_duplicate_extras": int(raw["exact_duplicate"].sum()),
        "empty_text_raw": int(raw["clean_text"].eq("").sum()), "invalid_ratings": int((~raw["valid_rating"]).sum()),
        "empty_text_after_dedup": int((~raw["exact_duplicate"] & raw["clean_text"].eq("")).sum()),
        "raw_users": int(raw["reviewerID"].nunique()), "raw_products": int(raw["asin"].nunique()),
        "eligible_users": int(eligible["reviewerID"].nunique()), "eligible_products": int(eligible["asin"].nunique()),
        "raw_rating_counts": {str(k): int(v) for k, v in raw["overall"].value_counts().sort_index().items()},
        "eligible_rating_counts": {str(k): int(v) for k, v in eligible["overall"].value_counts().sort_index().items()},
        "eligible_label_counts": {label: int((eligible["label"] == label).sum()) for label in LABELS},
        "sample_label_counts": {label: int((sample["label"] == label).sum()) for label in LABELS},
        "mean_rating": float(eligible["overall"].mean()), "word_length": describe(eligible["word_count"]),
        "character_length": describe(eligible["character_count"]), "product_reviews": describe(products["reviews"]),
        "user_reviews": describe(users["reviews"]), "length_fences": fences,
        "length_outliers": int(eligible["length_outlier"].sum()), "one_word_reviews": int((eligible["word_count"] == 1).sum()),
        "normalized_text_duplicate_extras": int(normalized_text.duplicated().sum()),
        "user_product_duplicate_extras": int(eligible.duplicated(["reviewerID", "asin"]).sum()),
        "repeated_user_rating_text_extras": int(eligible.assign(normalized_text=normalized_text).duplicated(["reviewerID", "overall", "normalized_text"]).sum()),
        "top_product": str(products["reviews"].idxmax()), "top_product_reviews": int(products["reviews"].max()),
        "top10_product_share": float(products["reviews"].nlargest(10).sum() / len(eligible)),
        "date_min": str(eligible["date"].min().date()), "date_max": str(eligible["date"].max().date()),
        "unparsed_display_dates": int(parsed_dates.isna().sum()),
        "date_disagreements": int((parsed_dates.dt.date != raw["date"].dt.date).sum()),
        "verified_counts": {str(k): int(v) for k, v in eligible["verified"].value_counts().items()},
        "verified_mean_rating": {str(k): float(v) for k, v in eligible.groupby("verified")["overall"].mean().items()},
        "image_reviews": int(image_present.sum()), "image_mean_rating": {str(k): float(v) for k, v in eligible.groupby(image_present)["overall"].mean().items()},
        "image_count_distribution": dict(Counter(eligible["image"].map(lambda x: len(x) if isinstance(x, list) else 0))),
        "style_key_counts": dict(style_keys), "style_present": int(eligible["style"].notna().sum()),
        "vote_recorded": int(valid_votes.notna().sum()), "vote_stats": describe(valid_votes.dropna()),
        "vote_rating_correlation": float(valid_votes.corr(eligible["overall"], method="spearman")),
        "length_rating_correlation": float(eligible["word_count"].corr(eligible["overall"], method="spearman")),
        "summary_present": int(eligible["summary"].notna().sum()),
        "star_template_titles": int(eligible["summary"].fillna("").str.fullmatch(r"(?:One|Two|Three|Four|Five) Stars?", case=False).sum()),
        "both_correct": int(((sample["vader_prediction"] == sample["label"]) & (sample["textblob_prediction"] == sample["label"])).sum()),
        "vader_only_correct": int(((sample["vader_prediction"] == sample["label"]) & (sample["textblob_prediction"] != sample["label"])).sum()),
        "textblob_only_correct": int(((sample["vader_prediction"] != sample["label"]) & (sample["textblob_prediction"] == sample["label"])).sum()),
        "both_wrong": int(((sample["vader_prediction"] != sample["label"]) & (sample["textblob_prediction"] != sample["label"])).sum()),
        "prediction_agreement": float((sample["vader_prediction"] == sample["textblob_prediction"]).mean()),
    }
    save_json(output / "eda_summary.json", summary)
    save_json(output / "metrics.json", all_metrics)
    save_json(output / "column_audit.json", raw_audit)
    manifest = {"input_file": input_path.name, "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
                "source_page": "https://nijianmo.github.io/amazon/index.html",
                "download_url": "http://jmcauley.ucsd.edu/data/amazon_v2/categoryFilesSmall/All_Beauty_5.json.gz",
                "dataset_version": "Amazon Review Data 2018, All Beauty 5-core",
                "seed": seed, "sample_size": sample_size, "input_column": "reviewText",
                "vader_threshold": .05, "textblob_threshold": .1, "labels_order": LABELS,
                "python": platform.python_version(),
                "packages": {name: importlib.metadata.version(name) for name in ["pandas", "numpy", "matplotlib", "scikit-learn", "textblob", "vaderSentiment"]},
                "sample_source_rows": sample["source_row"].astype(int).tolist()}
    save_json(output / "run_manifest.json", manifest)
    # Supplementary unique-text slice diagnoses repetition; it is not the primary random test.
    unique_slice = sample.assign(text_key=sample["clean_text"].str.casefold()).drop_duplicates("text_key")
    save_json(output / "unique_text_sensitivity.json", {"n": len(unique_slice),
        "VADER": metrics(unique_slice["label"], unique_slice["vader_prediction"]),
        "TextBlob": metrics(unique_slice["label"], unique_slice["textblob_prediction"])})
    make_figures(raw, eligible, sample, all_metrics, figures)
    print(f"Raw: {len(raw)}; eligible: {len(eligible)}; random sample: {len(sample)}; seed: {seed}")
    print(pd.DataFrame(comparison).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print(f"Outputs: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/raw/All_Beauty_5.json.gz")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    parser.add_argument("--sample-size", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    run(args.input, args.output, args.sample_size, args.seed)
