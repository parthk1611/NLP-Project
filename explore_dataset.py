"""COMP262 Team 2 Section 1: detailed All Beauty dataset exploration.

Run this file in VS Code to explore the entire subset without running models.
It reuses the existing Phase 1 loader and cleaning rules. The raw file is preserved.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from phase1 import ROOT, LABELS, COLORS, column_audit, describe, load_records, prepare, save_json
import matplotlib.pyplot as plt


def profile(frame):
    """Count records and entities; review-count statistics give each entity one vote."""
    text = frame.loc[frame["clean_text"].ne("")]
    products = frame.groupby("asin").size()
    users = frame.groupby("reviewerID").size()
    ratings = frame["overall"].value_counts().reindex(range(1, 6), fill_value=0)
    verified = frame["verified"].value_counts()
    return {
        "records": len(frame), "users": len(users), "products": len(products),
        "mean_rating": float(frame["overall"].mean()), "median_rating": float(frame["overall"].median()),
        "rating_counts": {str(k): int(v) for k, v in ratings.items()},
        "positive_rating_share": float(frame["overall"].isin([4, 5]).mean()),
        "reviews_per_product": describe(products), "reviews_per_user": describe(users),
        "product_count_frequency": {str(k): int(v) for k, v in products.value_counts().sort_index().items()},
        "user_count_frequency": {str(k): int(v) for k, v in users.value_counts().sort_index().items()},
        "top_product": str(products.idxmax()), "top_product_reviews": int(products.max()),
        "top_product_share": float(products.max() / len(frame)),
        "top10_product_share": float(products.nlargest(10).sum() / len(frame)),
        "products_below_five": int((products < 5).sum()), "users_below_five": int((users < 5).sum()),
        "nonempty_text_records": len(text), "words": describe(text["word_count"]),
        "characters": describe(text["character_count"]),
        "verified_counts": {str(k): int(v) for k, v in verified.items()},
    }


def create_charts(raw, eligible, output):
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "figure.facecolor": "white"})
    def save(fig, name):
        fig.tight_layout()
        fig.savefig(output / f"{name}.png", dpi=180, bbox_inches="tight")
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    for ax, frame, title in zip(axes, [raw, eligible], [f"Original file: {len(raw):,} records", f"Eligible records: {len(eligible):,}"]):
        counts = frame.overall.value_counts().reindex(range(1, 6), fill_value=0)
        ax.bar(counts.index.astype(str), counts, color=[COLORS[0], COLORS[0], COLORS[1], COLORS[2], COLORS[2]])
        for x, n in enumerate(counts):
            ax.text(x, n, str(n), ha="center", va="bottom", fontsize=10)
        ax.set(title=title, xlabel="Star rating", ylabel="Review count", ylim=(0, counts.max() * 1.15))
    save(fig, "ratings")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    counts = eligible.groupby("asin").size().sort_values(ascending=False)
    axes[0].barh(counts.head(10).index[::-1], counts.head(10).values[::-1], color=COLORS[2])
    axes[0].set(title="Top ten products", xlabel="Eligible review count")
    for frame, label, color in [(raw, "Raw", COLORS[0]), (eligible, "Eligible", COLORS[2])]:
        values = np.sort(frame.groupby("asin").size().to_numpy())
        cumulative = np.r_[0, np.cumsum(values) / values.sum()]
        axes[1].plot(np.linspace(0, 1, len(cumulative)), cumulative, label=label, color=color, linewidth=2)
    axes[1].plot([0, 1], [0, 1], linestyle="--", color="gray", label="Equal review counts")
    axes[1].set(title="Review concentration across products", xlabel="Share of products (least reviewed first)", ylabel="Cumulative share of reviews")
    axes[1].legend(fontsize=9)
    save(fig, "product_concentration")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    counts = eligible.groupby("asin").size()
    bands = pd.cut(counts, bins=[0, 4, 9, 24, 49, 99, 249, 499, np.inf],
                   labels=["1-4", "5-9", "10-24", "25-49", "50-99", "100-249", "250-499", "500+"])
    frequency = bands.value_counts(sort=False)
    axes[0].bar(frequency.index.astype(str), frequency, color=COLORS[2])
    for i, count in enumerate(frequency):
        axes[0].text(i, count, str(count), ha="center", va="bottom", fontsize=9)
    axes[0].set(title="Reviews per product", xlabel="Eligible review-count range", ylabel="Number of products", ylim=(0, frequency.max() * 1.15))
    axes[0].tick_params(axis="x", rotation=40)
    for frame, color, label in [(raw, COLORS[0], "Raw"), (eligible, COLORS[2], "Eligible")]:
        frequency = frame.groupby("reviewerID").size().value_counts().reindex(range(3, 13), fill_value=0)
        offset = -.18 if label == "Raw" else .18
        axes[1].bar(frequency.index + offset, frequency, width=.36, color=color, label=label)
    axes[1].set(title="Reviews per user", xlabel="Reviews per user", ylabel="Number of users", yscale="log", xticks=range(3, 13))
    axes[1].legend()
    save(fig, "entity_distributions")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    axes[0].hist(eligible.word_count, bins=45, color=COLORS[2], edgecolor="white")
    axes[0].set(title="Full review length range", xlabel="Whitespace-separated words", ylabel="Number of reviews", yscale="log")
    percentile95 = eligible.word_count.quantile(.95)
    central = eligible.loc[eligible.word_count <= percentile95, "word_count"]
    axes[1].hist(central, bins=28, color=COLORS[2], edgecolor="white")
    median = eligible.word_count.median()
    axes[1].axvline(median, color=COLORS[0], linestyle="--", label=f"Median: {median:g} words")
    axes[1].set(title="Closer view up to the 95th percentile", xlabel=f"Words (reviews over {percentile95:g} omitted here)", ylabel="Number of reviews")
    axes[1].legend(fontsize=9)
    save(fig, "review_lengths")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    axes[0].boxplot([eligible.loc[eligible.overall == i, "word_count"] for i in range(1, 6)], tick_labels=range(1, 6), showfliers=False)
    axes[0].set(title="Length by rating", xlabel="Star rating", ylabel="Words (outliers omitted from plot)")
    medians = eligible.groupby("overall").word_count.median()
    axes[1].bar(medians.index.astype(int).astype(str), medians, color=[COLORS[0], COLORS[0], COLORS[1], COLORS[2], COLORS[2]])
    for i, n in enumerate(medians):
        axes[1].text(i, n, str(int(n)), ha="center", va="bottom")
    axes[1].set(title="Median length by rating", xlabel="Star rating", ylabel="Words", ylim=(0, medians.max() * 1.15))
    save(fig, "length_by_rating")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    years = eligible.groupby(eligible.date.dt.year).agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    axes[0].bar(years.index.astype(int).astype(str), years.reviews, color=COLORS[2])
    axes[0].tick_params(axis="x", rotation=55)
    axes[0].set(title="Review volume by year", ylabel="Eligible review count")
    axes[1].plot(years.index, years.mean_rating, marker="o", color=COLORS[0])
    axes[1].set(title="Mean rating by year", xlabel="Year", ylabel="Mean star rating", ylim=(1, 5.15))
    axes[1].tick_params(axis="x", rotation=55)
    save(fig, "time_patterns")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    cross = pd.crosstab(eligible.verified, eligible.label, normalize="index").reindex(columns=LABELS, fill_value=0)
    cross.plot.bar(stacked=True, ax=axes[0], color=COLORS, rot=0)
    axes[0].set(title="Ratings by purchase verification", xlabel="Verified purchase", ylabel="Share of reviews")
    axes[0].legend(fontsize=9, loc="lower left")
    image_presence = eligible.image.map(lambda x: isinstance(x, list) and len(x) > 0)
    image_counts = image_presence.value_counts().reindex([False, True], fill_value=0)
    axes[1].bar(["No image recorded", "Image recorded"], image_counts, color=COLORS[2])
    for i, n in enumerate(image_counts):
        axes[1].text(i, n, str(n), ha="center", va="bottom")
    axes[1].set(title="Review images", ylabel="Eligible review count", ylim=(0, image_counts.max() * 1.15))
    save(fig, "verified_images")

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.8))
    votes = pd.to_numeric(eligible.vote.astype("string").str.replace(",", "", regex=False), errors="coerce").dropna()
    frequency = votes.value_counts().sort_index()
    axes[0].scatter(frequency.index, frequency, color=COLORS[2], s=38)
    axes[0].set(title="Recorded helpfulness votes", xlabel="Votes (log scale)", ylabel="Number of reviews (log scale)", xscale="log", yscale="log")
    keys = Counter(key.strip().rstrip(":") for style in eligible["style"].dropna() for key in style)
    axes[1].barh(list(keys), list(keys.values()), color=COLORS[2])
    axes[1].set(title="Product variant fields", xlabel="Eligible reviews with field")
    save(fig, "votes_style")


def run(input_path, output):
    output.mkdir(parents=True, exist_ok=True)
    figures = output / "figures"
    figures.mkdir(exist_ok=True)
    records = load_records(input_path)
    raw, eligible, fences = prepare(records)
    unique = raw.loc[~raw.exact_duplicate].copy()
    groups = eligible.assign(text_key=eligible.clean_text.str.casefold()).groupby(
        ["reviewerID", "overall", "text_key"], sort=False
    ).agg(records=("source_row", "size"), products=("asin", "nunique"), dates=("unixReviewTime", "nunique"))
    text_keys = eligible.clean_text.str.casefold()
    duplicates = {
        "exact_extra_records": int(raw.exact_duplicate.sum()),
        "exact_duplicate_groups": int(pd.Series([json.dumps(r, sort_keys=True, ensure_ascii=False) for r in records]).value_counts().gt(1).sum()),
        "distinct_normalized_texts": int(text_keys.nunique()),
        "normalized_text_extra_records": int(text_keys.duplicated().sum()),
        "repeated_user_product_extra_records": int(eligible.duplicated(["reviewerID", "asin"]).sum()),
        "same_user_rating_text_extra_records": int(len(eligible) - len(groups)),
        "same_user_rating_text_repeated_groups": int((groups.records > 1).sum()),
        "cross_product_user_rating_text_groups": int((groups.products > 1).sum()),
        "records_in_cross_product_groups": int(groups.loc[groups.products > 1, "records"].sum()),
        "repeated_groups_with_one_date": int(((groups.records > 1) & (groups.dates == 1)).sum()),
    }
    longest = eligible.nlargest(10, "word_count")
    longest[["source_row", "asin", "overall", "word_count", "character_count", "clean_text"]].to_csv(output / "longest_reviews.csv", index=False)
    groups.reset_index().to_csv(output / "repeated_review_groups.csv", index=False)
    length_rating = eligible.groupby("overall").agg(reviews=("source_row", "size"), mean_words=("word_count", "mean"),
        median_words=("word_count", "median"), mean_characters=("character_count", "mean"))
    length_rating.to_csv(output / "length_by_rating.csv")
    summary_lengths = eligible.summary.map(lambda x: len(x.split()) if isinstance(x, str) else np.nan).dropna()
    display_dates = pd.to_datetime(raw.reviewTime, format="%m %d, %Y", errors="coerce", utc=True)
    votes = pd.to_numeric(eligible.vote.astype("string").str.replace(",", "", regex=False), errors="coerce")
    images = eligible.image.map(lambda x: isinstance(x, list) and len(x) > 0)
    audit = column_audit(records)
    audit_export = pd.DataFrame(audit)
    for column in ["types", "top_values"]:
        audit_export[column] = audit_export[column].map(json.dumps)
    audit_export.to_csv(output / "column_audit.csv", index=False)
    save_json(output / "column_audit.json", audit)
    products = eligible.groupby("asin").agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"), mean_words=("word_count", "mean"))
    products.sort_values("reviews", ascending=False).to_csv(output / "product_statistics.csv")
    users = eligible.groupby("reviewerID").agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    users.sort_values("reviews", ascending=False).to_csv(output / "user_statistics.csv")
    years = eligible.groupby(eligible.date.dt.year).agg(reviews=("source_row", "size"), mean_rating=("overall", "mean"))
    years.to_csv(output / "year_statistics.csv", index_label="year")
    stats = {
        "raw": profile(raw), "after_exact_dedup": profile(unique), "eligible": profile(eligible),
        "duplicates": duplicates,
        "excluded_empty_text_after_dedup": int(unique.clean_text.eq("").sum()),
        "invalid_ratings": int((~raw.valid_rating).sum()),
        "length_outlier_fence": fences, "length_outliers": int(eligible.length_outlier.sum()),
        "length_outlier_percent": float(100 * eligible.length_outlier.mean()),
        "one_word_reviews": int((eligible.word_count == 1).sum()),
        "five_words_or_less": int((eligible.word_count <= 5).sum()),
        "more_than_100_words": int((eligible.word_count > 100).sum()),
        "length_rating_spearman": float(eligible.word_count.corr(eligible.overall, method="spearman")),
        "date_min": str(eligible.date.min().date()), "date_max": str(eligible.date.max().date()),
        "date_mismatches": int((display_dates.dt.date != raw.date.dt.date).sum()),
        "unparsed_display_dates": int(display_dates.isna().sum()),
        "summary_word_length": describe(summary_lengths),
        "star_template_titles": int(eligible.summary.fillna("").str.fullmatch(r"(?:One|Two|Three|Four|Five) Stars?", case=False).sum()),
        "verified_mean_rating": {str(k): float(v) for k, v in eligible.groupby("verified").overall.mean().items()},
        "recorded_votes": int(votes.notna().sum()), "votes": describe(votes.dropna()),
        "vote_rating_spearman": float(votes.corr(eligible.overall, method="spearman")),
        "images_recorded": int(images.sum()),
        "image_mean_rating": {str(k): float(v) for k, v in eligible.groupby(images).overall.mean().items()},
        "style_records": int(eligible["style"].notna().sum()),
        "style_key_counts": dict(Counter(key.strip().rstrip(":") for style in eligible["style"].dropna() for key in style)),
        "longest_review_source_row": int(longest.iloc[0].source_row),
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
    }
    save_json(output / "exploration_summary.json", stats)
    for title, frame in [("Raw", raw), ("Eligible", eligible)]:
        for column, kind in [("asin", "product"), ("reviewerID", "user")]:
            frequency = frame.groupby(column).size().value_counts().sort_index()
            frequency.rename_axis("reviews_per_entity").rename("number_of_entities").to_csv(output / f"{title.lower()}_{kind}_frequency.csv")
    create_charts(raw, eligible, figures)
    print("COMP262 TEAM 2 - SECTION 1 DATASET EXPLORATION")
    print(f"Original records: {len(raw):,}; users: {raw.reviewerID.nunique():,}; products: {raw.asin.nunique():,}")
    print(f"Exact duplicate extras: {duplicates['exact_extra_records']:,}; unique records: {len(unique):,}")
    print(f"Eligible nonempty records: {len(eligible):,}; mean rating: {eligible.overall.mean():.3f}/5")
    print("\nRaw / eligible rating counts:")
    print(pd.DataFrame({"raw": raw.overall.value_counts().sort_index(), "eligible": eligible.overall.value_counts().sort_index()}).to_string())
    print(f"\nEligible length: mean {eligible.word_count.mean():.2f}, median {eligible.word_count.median():.0f}, max {eligible.word_count.max():.0f} words")
    print(f"Length outliers: {stats['length_outliers']} above {fences['upper_fence']:.1f} words; retained")
    print(f"Top ten products: {stats['eligible']['top10_product_share']:.2%} of eligible reviews")
    print(f"Repeated normalized text extras: {duplicates['normalized_text_extra_records']:,}")
    print(f"Cross-product same-user/rating/text groups: {duplicates['cross_product_user_rating_text_groups']:,}")
    print(f"Observed RAW minimum reviews per product/user: {stats['raw']['reviews_per_product']['min']:.0f}/{stats['raw']['reviews_per_user']['min']:.0f}")
    print(f"Outputs: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/raw/All_Beauty_5.json.gz")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/exploration")
    args = parser.parse_args()
    run(args.input, args.output)
