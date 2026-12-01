"""Build the exploration report, or the combined report with --checkpoint."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--checkpoint", action="store_true")
CHECKPOINT = parser.parse_args().checkpoint
OUT = ROOT / "outputs/exploration"
DEST = ROOT / "deliverables"
S = json.loads((OUT / "exploration_summary.json").read_text())
AUDIT = json.loads((OUT / "column_audit.json").read_text())
R, E, D = S["raw"], S["eligible"], S["duplicates"]
TEAM = [
    ("Rishi Goyal", "301361102"), ("Harsh Eary", "301419409"),
    ("Manav Chaudhary", "301344184"), ("Jasdish Singh", "301416987"),
    ("Parth Kevadiya", "301492239"), ("Steven Gong", "30124227"),
]

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.5), Inches(11)
section.top_margin = section.bottom_margin = Inches(.7)
section.left_margin = section.right_margin = Inches(.75)
section.footer_distance = Inches(.3)
normal = doc.styles["Normal"]
normal.font.name, normal.font.size = "Calibri", Pt(11)
normal.paragraph_format.space_after = Pt(7)
normal.paragraph_format.line_spacing = 1.08
for style in ["Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3"]:
    doc.styles[style].font.color.rgb = RGBColor(0, 0, 0)
    doc.styles[style].font.name = "Calibri"
doc.styles["Title"].font.size = Pt(27)
doc.styles["Heading 1"].font.size = Pt(20)
doc.styles["Heading 2"].font.size = Pt(13)
for border in doc.styles.element.xpath(".//w:pBdr"):
    border.getparent().remove(border)
TITLE = "All Beauty Sentiment Analysis" if CHECKPOINT else "All Beauty Dataset Exploration"
doc.core_properties.title = TITLE
doc.core_properties.author = "COMP262 Team 2"
zoom = doc.settings.element.find(qn("w:zoom"))
if zoom is not None:
    zoom.set(qn("w:percent"), "100")
footer = section.footer.paragraphs[0]
footer.alignment = 2
footer.add_run("COMP262 Team 2  |  ").font.size = Pt(9)
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
footer._p.append(field)
md = []


def para(text, bold=False):
    p = doc.add_paragraph()
    p.add_run(text).bold = bold
    md.append(text + "\n")
    return p


def heading(text, level=1):
    doc.add_heading(text, level=level)
    md.append("#" * (level + 1) + " " + text + "\n")


def page(title):
    doc.add_page_break()
    heading(title)


def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    widths = widths or [7 / len(headers)] * len(headers)
    for i, width in enumerate(widths):
        t.columns[i].width = Inches(width)
    for i, value in enumerate(headers):
        t.rows[0].cells[i].text = str(value)
    for row in rows:
        cells = t.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = str(value)
    for ri, row in enumerate(t.rows):
        for ci, cell in enumerate(row.cells):
            cell.width = Inches(widths[ci])
            tcpr = cell._tc.get_or_add_tcPr()
            shade = OxmlElement("w:shd")
            shade.set(qn("w:val"), "clear")
            shade.set(qn("w:fill"), "E8ECEA" if ri == 0 else ("F5F6F5" if ri % 2 == 0 else "FFFFFF"))
            tcpr.append(shade)
            borders = OxmlElement("w:tcBorders")
            for side in ["top", "left", "bottom", "right"]:
                edge = OxmlElement("w:" + side)
                for name, value in [("val", "single"), ("sz", "4"), ("color", "D9D9D9")]:
                    edge.set(qn("w:" + name), value)
                borders.append(edge)
            tcpr.insert_element_before(borders, "w:shd")
            margins = OxmlElement("w:tcMar")
            for side in ["top", "left", "bottom", "right"]:
                edge = OxmlElement("w:" + side)
                edge.set(qn("w:w"), "85")
                edge.set(qn("w:type"), "dxa")
                margins.append(edge)
            tcpr.append(margins)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.0
                if ci > 0 and len(str(row.cells[ci].text)) < 18:
                    p.alignment = 1
                for run in p.runs:
                    run.font.size = Pt(10)
                    run.bold = ri == 0
        # Rows can expand but cannot be split over pages.
        props = row._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    md.append("| " + " | ".join(map(str, headers)) + " |")
    md.append("| " + " | ".join("---" for _ in headers) + " |")
    md.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    md.append("")


def figure(name, caption, width=7):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(str(OUT / "figures" / (name + ".png")), width=Inches(width))
    p = doc.add_paragraph(caption)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = False
    for run in p.runs:
        run.font.size = Pt(9)
    md.append(f"![{caption}](../outputs/exploration/figures/{name}.png)\n")


def fmt(value, digits=2):
    return f"{value:,.{digits}f}"


# Cover
doc.add_paragraph().paragraph_format.space_after = Pt(30)
doc.add_paragraph(TITLE, style="Title")
doc.add_paragraph("COMP262 Natural Language Processing and Recommender Systems", style="Subtitle")
md.extend(["# " + TITLE + "\n", "COMP262 Team 2\n"])
para("Phase 1 and Phase 2 through Checkpoint 3" if CHECKPOINT else "Phase 1 Section 1", bold=True)
para("Team 2  |  Professor Mayy Habayeb  |  " + ("December 1 2026" if CHECKPOINT else "October 8 2026"))
table(["Student name", "Student ID"], TEAM, [4.7, 2.3])
para("This report explores the full All Beauty 5-core file before sentiment modelling. It describes the attributes, review activity, text lengths, outliers, missing values, and several kinds of duplication. Raw counts are distinguished from an eligible comparison dataset containing one copy of each exact record with nonempty review text.")
para("The strongest findings are the concentration of reviews in a few products, the predominance of five-star ratings, and repeated text attached to multiple product IDs. These patterns affect how representative and independent later model evaluations can be.")
if CHECKPOINT:
    para("Sections 1-10 retain the Phase 1 exploration. Sections 11-13 document cleaning, the three lexicons considered, and the two implemented lexicon evaluations. Sections 14-17 cover the full-data sample and initial five-model comparison. Final Phase 2 test evaluation, review-score enhancement, and local LLM tasks are outside this checkpoint. Course coverage of the chosen text representation has not been confirmed.")
    page("Contents")
    table(["Section", "Page"], [
        ["1 Dataset source and overall counts", 3], ["2 Attributes and missing values", 4],
        ["3 Distribution of reviews across products", 5], ["4 Reviews per product and per user", 6],
        ["5 Review lengths and outliers", 7], ["6 What review lengths reveal", 8],
        ["7 Duplicates and repeated text", 9], ["8 Time patterns and verified purchases", 10],
        ["9 Helpfulness votes variants and images", 11], ["10 Main findings and reproducibility", 12],
        ["11 Phase 1 preprocessing and feature choices", 13], ["12 Lexicon study and selected methods", 14],
        ["13 Phase 1 evaluation and conclusions", 15], ["14 Phase 2 full dataset and selected subset", 16],
        ["15 Sampling splitting and text representation", 17], ["16 Initial modelling and two selected models", 18],
        ["17 Rubric progress project plan and remaining work", 20],
    ], [6.3, .7])
    md.append("Sections 1-10: Phase 1 exploration; 11-13: Phase 1 preprocessing and lexicons; 14-16: Phase 2 data and modelling; 17: progress, plan, and remaining work.\n")

page("1 Dataset source and overall counts")
para("We use All_Beauty_5.json.gz from the Amazon Review Data 2018 collection published by Jianmo Ni and colleagues. The assignment assigns All Beauty to Team 2 and requires the small k-core subset for Phase 1. The publisher lists 5,269 reviews for this file; our downloaded file contains the same number [1].")
para("The primary exploration describes all 5,269 raw records. To measure how obvious duplicates affect the findings, we also analyze 4,238 eligible records. This comparison first removes 1,027 exact duplicate copies, leaving 4,242 distinct records, and then excludes four remaining records with empty review text. It preserves long reviews and optional missing fields. No 1,000-review sample is used for this section.")
table(["Measure", "Raw file", "Eligible comparison"], [
    ["Review records", f"{R['records']:,}", f"{E['records']:,}"],
    ["Distinct users", R['users'], E['users']], ["Distinct products", R['products'], E['products']],
    ["Mean star rating", fmt(R['mean_rating'], 3), fmt(E['mean_rating'], 3)],
    ["Median star rating", 5, 5],
    ["Four or five stars", f"{R['positive_rating_share']:.2%}", f"{E['positive_rating_share']:.2%}"],
], [3.6, 1.7, 1.7])
figure("ratings", "Figure 1 Rating counts before and after exact deduplication and exclusion of empty text")
para("Five-star ratings account for 4,649 raw reviews. Negative ratings (one or two stars) total 179, and three-star ratings total 109. The predominance of positive ratings remains after cleanup. A later comparison should therefore include metrics that give minority classes visibility rather than relying on accuracy alone.")

page("2 Attributes and missing values")
para("All 12 attributes are explored. Missing counts below refer to the original file. Nested dictionaries and image lists are preserved for auditing; they are not converted into sentiment input. The companion column_audit.json also records types, distinct nonmissing values, and the five most frequent values of every attribute.")
meaning = {
    "asin": "Product identifier used to group reviews", "image": "List of review image URLs",
    "overall": "Customer rating from one to five stars", "reviewText": "Main customer review body",
    "reviewTime": "Human-readable review date", "reviewerID": "Customer identifier used to group users",
    "reviewerName": "Displayed customer name", "style": "Variant attributes such as size or color",
    "summary": "Review title", "unixReviewTime": "Review date as Unix timestamp",
    "verified": "Whether Amazon marks the purchase verified", "vote": "Recorded helpfulness votes as text",
}
table(["Attribute", "Meaning", "Missing", "Distinct"],
      [[x['column'], meaning[x['column']], x['missing'], x['unique_nonmissing']] for x in AUDIT],
      [1.35, 3.95, .8, .9])
para("Product IDs, customer IDs, ratings, dates, verified flags, and displayed names are complete. Review text and titles each have five missing entries (0.095%). Variant details are absent from 645 records (12.24%), helpfulness votes from 4,717 (89.52%), and images from 5,171 (98.14%).")
para("An absent vote field is treated as unrecorded, not as an observed zero. An absent image field indicates no image recorded in the file and does not invalidate the text. The 991 customer IDs correspond to 905 distinct displayed names; repeated names such as Amazon Customer make reviewerName unsuitable as a unique identifier.")
para("The publisher labels the download 5-core, but the actual raw file has 32 product IDs with fewer than five reviews and one user ID with four reviews. The raw minimum is one review per product and four per user. This is already true before cleanup, so it cannot be explained solely by our duplicate removal. We report the observed counts rather than assuming a strict five-review invariant.")

page("3 Distribution of reviews across products")
para("We distinguish review share across product IDs from the frequency distribution of reviews per product. Review share asks which products dominate the dataset; the next section asks how many products have small or large review counts.")
figure("product_concentration", "Figure 2 Leading products and cumulative review concentration")
products = list(csv.DictReader((OUT / "product_statistics.csv").open()))[:10]
table(["Product ID", "Eligible reviews", "Mean rating"],
      [[p['asin'], p['reviews'], fmt(float(p['mean_rating']), 3)] for p in products], [3.2, 1.9, 1.9])
para(f"The top ten of 85 products account for {R['top10_product_share']:.2%} of raw reviews and {E['top10_product_share']:.2%} of eligible reviews. Product {E['top_product']} has 1,794 raw records but only 879 eligible records. Its share falls from {R['top_product_share']:.2%} to {E['top_product_share']:.2%}, showing how exact duplication can exaggerate a product's apparent review activity.")
para("The cumulative curves sort products from least to most reviewed. A curve far below the diagonal means that a small share of products contributes most reviews. Therefore, conclusions drawn from all review rows predominantly describe the heavily reviewed products, and should not be presented as equally representative of all 85 products.")

page("4 Reviews per product and per user")
figure("entity_distributions", "Figure 3 Frequency of review activity per product and per user with a logarithmic user-count axis")
rows = []
for label, key in [("Per product", "reviews_per_product"), ("Per user", "reviews_per_user")]:
    for metric, stat in [("Mean", "mean"), ("Median", "50%"), ("Minimum", "min"), ("Maximum", "max")]:
        rows.append([label + " " + metric.lower(), fmt(R[key][stat]), fmt(E[key][stat])])
table(["Measure", "Raw", "Eligible"], rows, [3.6, 1.7, 1.7])
para("Eligible product counts are strongly skewed: the mean is 49.86 reviews, while the median is five. Seventeen products have only one eligible review, and 34 have fewer than five. The maximum is 879. Large values are not deleted as outliers because they are a real feature of review concentration, not proof of corrupt records.")
para("User activity is much less dispersed. In the raw file, 764 of 991 users have exactly five reviews; after cleanup, 754 of 990 users have exactly four. Eligible user counts range from three to 11, with a median of four and mean of 4.28. These counts represent rows attached to an ID, and repeated cross-product text means they do not necessarily represent that many independently written opinions.")
para("All frequency tables are exported, so the graph can be checked against exact counts. For example, the raw user distribution is 1 user with four reviews, 764 with five, 191 with six, 13 with seven, 9 with eight, 9 with ten, 2 with eleven, and 2 with twelve.")

page("5 Review lengths and outliers")
para("Lengths use the main review body after HTML entity decoding, removal of markup, Unicode NFC normalization, and whitespace normalization. Word count means whitespace-separated tokens; punctuation remains attached to tokens and is not counted separately. Character counts include spaces in the normalized text. Raw length averages exclude five missing bodies, rather than treating missing text as a zero-word review.")
figure("review_lengths", "Figure 4 Full length range and a closer view of the shorter reviews")
table(["Length measure", "Raw nonempty words", "Eligible words", "Eligible characters"], [
    [label, fmt(R['words'][key]), fmt(E['words'][key]), fmt(E['characters'][key])]
    for label, key in [("Mean", "mean"), ("Median", "50%"), ("Minimum", "min"), ("25th percentile", "25%"),
                       ("75th percentile", "75%"), ("95th percentile", "95%"), ("Maximum", "max")]
], [2.2, 1.6, 1.6, 1.6])
para("The eligible mean of 38.47 words exceeds the median of 21, indicating a right tail of detailed reviews. The first and third quartiles are 8 and 45 words; their difference is 37. The upper outlier fence is 45 + 1.5 x 37 = 100.5 words. The lower fence is -47.5, so there are no lower-length outliers under this rule.")
para(f"There are {S['length_outliers']} reviews above the upper fence ({S['length_outlier_percent']:.2f}%). These are flagged, retained, and available for inspection. The longest review is source record {S['longest_review_source_row']}, with 962 words and 5,163 characters; inspection shows a detailed product discussion. Length alone does not justify deleting it.")

page("6 What review lengths reveal")
figure("length_by_rating", "Figure 5 Length differs across rating groups and three-star reviews have the largest median")
lengths = list(csv.DictReader((OUT / "length_by_rating.csv").open()))
table(["Stars", "Reviews", "Mean words", "Median words"],
      [[int(float(x['overall'])), x['reviews'], fmt(float(x['mean_words'])), int(float(x['median_words']))] for x in lengths], [.8, 1.4, 2.4, 2.4])
para("Three-star reviews have a median of 95 words and mean of 111.57, compared with a five-star median of 20 and mean of 33.73. This suggests that middling ratings in this subset often carry more explanation or mixed experiences. It does not establish why customers chose their ratings, and the smaller three-star group contains only 93 eligible reviews.")
para(f"The Spearman rank correlation between word count and star rating is {S['length_rating_spearman']:.3f}. This is a modest negative association, not evidence that longer writing causes lower ratings. Repeated review text, product mix, and customer overlap limit independence.")
para(f"At the short end, {S['one_word_reviews']} eligible reviews contain one word and {S['five_words_or_less']} contain five words or fewer ({S['five_words_or_less'] / E['records']:.2%}). Such reviews offer little context. Brief statements can still express sentiment, so they are retained rather than removed using an arbitrary minimum length.")
para("Review titles are much shorter: among 4,234 nonmissing eligible titles, the median is two words, the mean is 4.17, and the maximum is 27. There are 1,252 titles matching rating templates such as Five Stars. This finding supports using the review body rather than rating-revealing titles in later sentiment analysis.")

page("7 Duplicates and repeated text")
para("Duplicate counts below use different definitions and overlap; they must not be added together. Exact duplicates refer to all original attributes and are counted in the raw file. The remaining definitions describe the 4,238 eligible records. For text comparison, normalized bodies are case-folded; punctuation is retained.")
table(["Definition", "Measured result"], [
    ["Extra copies of an identical full record", "1,027 raw records across 991 groups"],
    ["Distinct normalized nonempty bodies", "1,356 among 4,238 eligible records"],
    ["Extra occurrences of normalized text", "2,882 eligible records"],
    ["Extra rows for the same user and product", "150 eligible records"],
    ["Extra rows for the same user, rating, and text", "2,862 eligible records"],
    ["Same user, rating, and text under multiple products", "968 groups containing 3,806 records"],
    ["Repeated user, rating, and text with one date", "976 of 977 repeated groups"],
], [3.75, 3.25])
para("Exact full-record copies have no additional attribute information, so one copy is retained for the eligible comparison. However, repeated text alone is not automatically removed: short phrases can legitimately recur, and the same text can be associated with different product IDs, dates, or ratings.")
with gzip.open(ROOT / "data/raw/All_Beauty_5.json.gz", "rt") as stream:
    raw_records = [json.loads(line) for line in stream]
first = raw_records[0]
seen_products = set()
examples = []
for index, row in enumerate(raw_records, 1):
    if row.get('reviewerID') == first['reviewerID'] and row.get('reviewText') == first['reviewText'] and row.get('overall') == first['overall'] and row.get('asin') not in seen_products:
        seen_products.add(row['asin'])
        examples.append([index, row['asin'], int(row['overall']), row['reviewTime']])
table(["Source record", "Product ID", "Stars", "Review date"], examples, [1.3, 2.2, .8, 2.7])
para("The example above has the same user, body text, rating, and date but different product IDs. It illustrates why full-record deduplication does not remove all repeated opinions. Shared or variant-related review aggregation is a possible explanation, but the review file alone does not confirm its cause; the pattern should not be labelled spam without additional evidence.")
para("Repeated text can overweight an opinion and make row-level results look more independent than they are. The 1,356 distinct normalized texts are not necessarily 1,356 distinct people or sentiment labels. Future evaluation can supplement the required random review sample with a unique-text or grouped analysis and clearly report the different unit of analysis.")

page("8 Time patterns and verified purchases")
para(f"Eligible reviews range from {S['date_min']} to {S['date_max']}. All human-readable review dates parse successfully and match their Unix timestamps. The file is a historical subset, not a measure of current All Beauty products or customer sentiment.")
figure("time_patterns", "Figure 6 Review volume and mean rating by year in the eligible comparison")
years = list(csv.DictReader((OUT / "year_statistics.csv").open()))
table(["Year", "Eligible reviews", "Mean rating"],
      [[x['year'], x['reviews'], fmt(float(x['mean_rating']), 3)] for x in years if int(x['year']) >= 2013], [1.4, 2.8, 2.8])
para("The largest annual volume is 1,001 reviews in 2016. The mean rating decreases from 4.931 in 2016 to 3.753 in 2018. The 2018 data stop in August, so its review count is not a full-year count. Annual rating changes may reflect different products and reviewers; they are descriptive patterns rather than a demonstrated decline in product quality.")
para("Verified purchases account for 4,280 raw reviews (81.23%) and 3,438 eligible reviews (81.12%). In the eligible set their mean rating is 4.813, compared with 4.578 for the 800 unverified reviews. Verification indicates purchase status recorded by Amazon, not that a review is objectively correct or free of bias.")

page("9 Helpfulness votes variants and images")
figure("votes_style", "Figure 7 Recorded helpfulness votes and the variant fields available in style dictionaries")
para("Helpfulness votes are recorded for 438 eligible reviews (10.33%). Among these, the median is three votes, the mean is 12.42, and the maximum is 1,341. The large gap between median and mean comes from a long upper tail. The Spearman correlation between recorded vote count and rating is only 0.043; this near-zero relationship applies to the subset with recorded votes, not to all reviews.")
para("Variant dictionaries appear in 3,606 eligible records (85.09%). Size is present in 3,394 reviews, Color in 304, Style Name in 40, Design in 21, Flavor in 12, and Scent Name in nine. A review can have multiple fields, so these counts overlap. The file does not supply a complete product-name or brand catalogue; product comparisons therefore use ASINs without inventing product descriptions.")
figure("verified_images", "Figure 8 Rating-label proportions by verification and the sparse availability of review images")
para("Only 78 eligible reviews contain image lists (1.84%): 62 contain one image, 12 contain two, and four contain three. Their mean rating is 4.590, compared with 4.772 for reviews without images recorded. This small, self-selected image group cannot establish that image attachment causes lower satisfaction.")

page("10 Main findings and reproducibility")
heading("Conclusions from dataset exploration", 2)
for text in [
    "The full subset has 5,269 records across 85 products and 991 users. Exact deduplication and exclusion of empty bodies leave 4,238 eligible records; raw and eligible denominators must remain separate.",
    "Ratings are strongly positive: 94.53% of raw reviews and 94.41% of eligible reviews have four or five stars. Minority ratings need explicit attention in later evaluation.",
    "Review activity is concentrated: the top ten products contribute 88.60% of eligible reviews. Product count averages conceal a much smaller median of five reviews.",
    "Review lengths have a long right tail. The median is 21 words; 359 detailed reviews exceed the IQR fence and are retained. Three-star reviews have substantially longer median bodies than five-star reviews.",
    "Exact duplicates are only part of the repetition problem. Same-user text and ratings recur across multiple product IDs, and the published 5-core label does not guarantee an observed five-review minimum in the raw file.",
    "Optional metadata are sparse, especially votes and images. Differences by year or metadata describe associations in this historical subset and do not establish causation or represent current Amazon reviews.",
]:
    para(text)
heading("How to reproduce this section", 2)
para("Run explore_dataset.py with the project's .venv interpreter. It analyzes the entire provided file and saves the detailed JSON summary, every-column audit, product and user statistics, exact frequency tables, longest-review records, repeated-review groups, and eight charts under outputs/exploration. It does not train or evaluate sentiment models. Shared loader and text-cleaning functions are imported from phase1.py.")
para("The input file remains unchanged. Its SHA256 checksum is " + S["input_sha256"] + ". This identifies the exact file used for the reported counts. Figures with logarithmic axes or omitted plot outliers are labelled; no review is removed just to improve a graph.")
heading("References", 2)
para("[1] Ni, J., Li, J., and McAuley, J. (2019). Justifying recommendations using distantly-labeled reviews and fine-grained aspects. Proceedings of EMNLP-IJCNLP, 188-197. Dataset page: https://nijianmo.github.io/amazon/index.html. All Beauty 5-core review file downloaded October 8 2026. Paper: https://aclanthology.org/D19-1018/.")
para("All numerical findings and charts in this section were computed from the downloaded review file. The report describes Section 1 of Phase 1; preprocessing choices and lexicon-model results belong in the later project sections.")

if CHECKPOINT:
    P2 = ROOT / "outputs/phase2"
    ds = json.loads((P2 / "data_summary.json").read_text())
    run = json.loads((P2 / "model_manifest.json").read_text())
    p1_metrics = json.loads((ROOT / "outputs/metrics.json").read_text())
    results = list(csv.DictReader((P2 / "model_comparison.csv").open()))
    baseline = json.loads((P2 / "majority_validation_metrics.json").read_text())
    split = ds["split"]
    figdir = P2 / "figures"
    figdir.mkdir(exist_ok=True)

    def checkpoint_figure(path, caption, width=7):
        doc.add_picture(str(path), width=Inches(width))
        p = doc.add_paragraph(caption)
        for run_text in p.runs:
            run_text.font.size = Pt(9)
        md.append(f"![{caption}]({path.relative_to(ROOT).as_posix().replace('outputs/', '../outputs/', 1)})\n")

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 3.7))
    labels = ["Negative", "Neutral", "Positive"]
    counts = [ds["selected"]["label_counts"][label] for label in labels]
    bars = axes[0].bar(labels, counts, color=["#A54350", "#8B806F", "#477A68"])
    axes[0].bar_label(bars)
    axes[0].set(title="Selected 10,000 reviews", ylabel="Review count", ylim=(0, max(counts) * 1.15))
    for name, key, offset in [("Training", "train_rating_counts", -.18), ("Locked test", "test_rating_counts", .18)]:
        total = sum(split[key].values())
        axes[1].bar([r + offset for r in range(1, 6)], [split[key][str(r)] / total for r in range(1, 6)], .36, label=name)
    axes[1].set(title="Rating proportions in each split", xlabel="Star rating", ylabel="Share", xticks=range(1, 6))
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(figdir / "data_split.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10.6, 3.5))
    bars = ax.barh([row["model"] for row in results][::-1], [float(row["mean_fold_macro_f1"]) for row in results][::-1], color="#477A68")
    ax.bar_label(bars, fmt="%.3f", padding=3)
    ax.axvline(baseline["report"]["macro avg"]["f1-score"], color="#A54350", linestyle="--", label="Always-positive baseline (pooled validation)")
    ax.set(xlim=(0, 1), xlabel="Mean validation macro F1", title="Initial model comparison: training folds only")
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    fig.savefig(figdir / "model_comparison.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4))
    for ax, name in zip(axes, run["selected_models"]):
        result = json.loads((P2 / f"{name.lower().replace(' ', '_')}_validation_metrics.json").read_text())
        matrix = result["confusion_matrix"]
        ax.imshow(matrix, cmap="Greens")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, str(matrix[i][j]), ha="center", va="center", color="white" if matrix[i][j] > max(map(max, matrix)) / 2 else "black")
        ax.set(title=name + " (validation)", xticks=range(3), yticks=range(3), xticklabels=labels, yticklabels=labels,
               xlabel="Predicted", ylabel="Rating-based label")
    fig.tight_layout()
    fig.savefig(figdir / "validation_confusion_matrices.png", dpi=160)
    plt.close(fig)

    page("11 Phase 1 preprocessing and feature choices")
    table(["Operation", "Implementation and reason"], [
        ["Exact duplicates", "Remove 1,027 repeated full records, keeping the first copy. Source line numbers remain available."],
        ["Missing review bodies", "Exclude four empty bodies after deduplication. Five empty bodies existed before deduplication."],
        ["Ratings", "Require a rating from 1 to 5; no invalid ratings were found. Map 1-2 to Negative, 3 to Neutral, and 4-5 to Positive."],
        ["Text cleaning", "Decode HTML entities, remove HTML tags, normalize Unicode NFC, collapse repeated whitespace, and trim ends."],
        ["Sentiment cues", "Preserve capitalization, punctuation, contractions, and negation. Do not stem, lemmatize, or remove stop words for the lexicons."],
        ["Outliers", "Retain the 359 long reviews beyond the 100.5-word IQR fence; length alone does not make a review invalid."],
        ["Missing optional fields", "Leave absent votes, images, titles, and variants missing. No text, votes, ratings, or other values were imputed."],
        ["Input and target", "Use reviewText as input and derive labels from overall. Product/user identifiers are for auditing, not sentiment features."],
        ["Review titles", "Do not merge summary into the input: 1,252 eligible titles explicitly state star labels such as Five Stars."],
    ], [1.7, 5.3])
    para("Example: <p>NOT good!!!</p>  I don't like it &amp; won't buy. becomes NOT good!!! I don't like it & won't buy. Cleaning removes formatting while retaining negative meaning and emphasis. The eligible output contains 4,238 rows. The original compressed data remain unchanged.")

    page("12 Lexicon study and selected methods")
    table(["Method", "How it works", "Decision"], [
        ["VADER", "Uses a sentiment lexicon plus rules for negation, emphasis, punctuation, and capitalization. Returns a normalized compound score.", "Selected: directly handles sentiment cues retained by our light cleaning."],
        ["TextBlob", "Its default PatternAnalyzer produces lexicon-based polarity in [-1, 1] and subjectivity in [0, 1].", "Selected: provides a simple contrasting polarity baseline without fitting on our labels."],
        ["SentiWordNet", "Assigns positive, negative, and objective scores to WordNet synsets; different senses can have different scores.", "Studied, not implemented: using it requires additional choices for word senses, part of speech, and review-level aggregation."],
    ], [1.0, 3.2, 2.8])
    para("The selection is based on implementation suitability and contrasting scoring behaviour, not a claim that the two packages always outperform SentiWordNet. Their lexical knowledge predates this dataset evaluation; no model is trained on the 1,000 evaluation labels. Sources [2]-[4] describe the methods.")
    heading("Recorded decision rules", 2)
    para("VADER: compound >= 0.05 is Positive; <= -0.05 is Negative; otherwise Neutral. TextBlob: polarity >= 0.10 is Positive; <= -0.10 is Negative; otherwise Neutral. The TextBlob threshold is an explicit project heuristic, not a universal TextBlob default. These existing thresholds were not tuned using Phase 2 validation or test results.")
    para("Both methods receive the same cleaned review bodies. Exactly 1,000 eligible reviews are sampled without replacement with random seed 262. This is a simple random sample, not a stratified sample: 23 Negative, 21 Neutral, and 956 Positive labels. Ratings are proxies for sentiment and may disagree with mixed or aspect-specific language.")

    page("13 Phase 1 evaluation and conclusions")
    table(["Method", "Accuracy", "Macro precision", "Macro recall", "Macro F1"], [
        [name, f"{value['accuracy']:.2%}", fmt(value['report']['macro avg']['precision'], 3),
         fmt(value['report']['macro avg']['recall'], 3), fmt(value['report']['macro avg']['f1-score'], 3)]
        for name, value in p1_metrics.items()
    ], [1.8, 1.1, 1.4, 1.4, 1.3])
    checkpoint_figure(ROOT / "outputs/figures/confusion_matrices.png", "Phase 1 confusion matrices on the same 1,000 sampled reviews; rows are rating labels and columns are predictions.")
    para("VADER correctly identifies 14/23 negative, 2/21 neutral, and 888/956 positive reviews. TextBlob identifies 6/23 negative, 13/21 neutral, and 795/956 positive reviews. VADER has the stronger macro F1 overall, while TextBlob recognizes more neutral reviews at the recorded thresholds. Always predicting Positive obtains 95.6% accuracy but only 0.326 macro F1. Therefore accuracy alone cannot establish useful minority-class performance.")
    para("These results evaluate agreement with rating-derived labels. Repeated text remains inside the sample, including legitimate recurring short phrases and cross-product repetition. They are not independent human sentiment annotations or proof of general performance across Amazon categories.")

    page("14 Phase 2 full dataset and selected subset")
    para("Phase 2 uses the full All Beauty category file from the same Amazon Review Data 2018 collection, downloaded December 1 2026. It is separate from the 5-core file used in Phase 1. We selected 10,000 reviews to exceed the required minimum of 2,000 while keeping a five-algorithm experiment manageable on the local computer.")
    table(["Measure", "Full raw file", "Eligible full file", "Selected subset"], [
        ["Rows", f"{ds['raw']['rows']:,}", f"{ds['eligible']['rows']:,}", f"{ds['selected']['rows']:,}"],
        ["Users", f"{ds['raw']['users']:,}", f"{ds['eligible']['users']:,}", f"{ds['selected']['users']:,}"],
        ["Products", f"{ds['raw']['products']:,}", f"{ds['eligible']['products']:,}", f"{ds['selected']['products']:,}"],
        ["Mean rating", fmt(ds['raw']['mean_rating'], 3), fmt(ds['eligible']['mean_rating'], 3), fmt(ds['selected']['mean_rating'], 3)],
        ["Median review words", ds['raw']['word_length']['50%'], ds['eligible']['word_length']['50%'], ds['selected']['word_length']['50%']],
    ], [2.2, 1.6, 1.6, 1.6])
    para(f"The full file contains {ds['exact_duplicate_extras']:,} exact duplicate extras and {ds['empty_text_raw']:,} empty review bodies. Removing exact copies and the {ds['empty_text_after_dedup']:,} remaining empty bodies leaves {ds['eligible']['rows']:,} usable reviews; invalid ratings: {ds['invalid_ratings']}. The same sentiment-preserving cleaning is reused. Full-file optional-field missingness is recorded in outputs/phase2/column_audit.json; no missing values are invented.")
    para(f"There are {ds['eligible_normalized_text_duplicate_extras']:,} extra occurrences of case-folded cleaned text in the eligible full file. New modelling rows retain one representative per such text. The original 1,000 Phase 1 evaluation rows remain intact even where they share text, preserving comparability. The full eligible length fence is {ds['length_fences']['upper_fence']:.1f} words; {ds['selected_length_outliers_retained']:,} selected long-review flags are retained, not removed.")
    product_stats, user_stats = ds['selected_reviews_per_product'], ds['selected_reviews_per_user']
    para(f"In the selected subset, reviews per product have median {product_stats['50%']:.0f}, mean {product_stats['mean']:.2f}, and maximum {product_stats['max']:.0f}; reviews per user have median {user_stats['50%']:.0f}, mean {user_stats['mean']:.2f}, and maximum {user_stats['max']:.0f}. The selected-column audit covers every original field, including missing optional values and common values. Exact product/user tables and review-length summaries by rating are saved in outputs/phase2.")
    checkpoint_figure(figdir / "data_split.png", "Phase 2 sentiment counts and original-rating proportions. Class imbalance remains; stratification preserves proportions rather than balancing classes.")

    page("15 Sampling splitting and text representation")
    para(ds["selection_method"])
    para("All 1,000 legacy reviews were matched by customer ID, product ID, rating, and cleaned body to full-file source rows. They are pinned within the 3,000-review test set. Additional test rows and the 7,000 training rows are sampled within star ratings using seed 262. Integer rating quotas use proportional allocation, with rounding to the required totals. This is a constrained rating-stratified split, not an unconstrained random split.")
    table(["Stars", "Training", "Locked test", "Selected total"], [
        [r, split['train_rating_counts'][str(r)], split['test_rating_counts'][str(r)], split['sample_rating_counts'][str(r)]]
        for r in range(1, 6)
    ], [1, 2, 2, 2])
    para(f"Audit: training/test source-row overlap = {split['train_test_source_overlap']}; case-folded cleaned-body overlap = {split['train_test_text_overlap']}; repeated training texts = {split['train_repeated_text_extras']}. The test set retains {split['test_repeated_text_extras']} repeated-body extras from the legacy sample. That makes the review-row test less independent than a unique-text evaluation. Matching text is completely excluded from training and validation folds.")
    representation = "TF-IDF" if run["representation"] == "tfidf" else "word counts"
    para(f"Implemented representation: {representation}. This is an explicit implementation choice for the initial checkpoint; confirmation that it was covered in the course remains pending. The pipeline lowercases tokens, preserves negation words, includes individual words and two-word phrases, keeps terms appearing in at least two fitting reviews, and caps the vocabulary at 5,000 features. No stop-word list is used. Apostrophes remain inside tokens. Punctuation and case remain in the stored cleaned review for lexicon use, although the machine-learning tokenizer normalizes case and omits punctuation symbols.")
    if run["representation"] == "tfidf":
        para("TF-IDF combines log-scaled term frequency with inverse document frequency and L2 normalization. It downweights terms appearing throughout the fitting data. The phrase not good can be a separate feature from good. Vocabulary and document frequencies are fitted inside each training fold; validation and locked test reviews cannot contribute terms or IDF values.")
    para("The full dataset is less skewed than the Phase 1 subset, but the selected 10,000 still contain 1,613 Negative, 798 Neutral, and 7,589 Positive labels. Each fitting fold calculates class-balanced sample weights: n_samples / (n_classes * class_count). The same weighting policy is supplied to all five algorithms. No resampling or synthetic text is used. Weights for a fold are calculated only from its fitting labels.")

    page("16 Initial modelling and two selected models")
    para("The five candidates are Logistic Regression, linear SVM, Multinomial Naive Bayes, Gradient Boosting, and an MLP. Each uses the same representation and three rating-stratified cross-validation folds within the 7,000 training reviews. Every review receives one out-of-fold prediction per configuration. Only training-fold labels determine weights and fitted parameters.")
    table(["Algorithm", "Two configurations compared"], [
        ["Logistic Regression", "C = 0.5 and 2.0; maximum 1,000 iterations"],
        ["Linear SVM", "C = 0.5 and 2.0; maximum 5,000 iterations"],
        ["Multinomial Naive Bayes", "alpha = 0.1 and 1.0"],
        ["Gradient Boosting", "50 and 100 estimators; maximum tree depth 2"],
        ["MLP", "alpha = 0.0001 and 0.01; one hidden layer of 64 units; maximum 200 iterations"],
    ], [2.4, 4.6])
    para("For each algorithm, retain the configuration with the highest mean fold macro F1. Rank the five retained configurations by that same metric, then refit the first two on all 7,000 training reviews. This is a small initial tuning comparison. The validation data are reused for configuration and algorithm selection, so the reported validation scores are selection results, not unbiased final test estimates.")
    table(["Algorithm", "Mean fold macro F1", "Pooled accuracy", "Pooled macro F1", "Selected"], [
        [row['model'], fmt(float(row['mean_fold_macro_f1']), 3), f"{float(row['accuracy']):.2%}",
         fmt(float(row['macro_f1']), 3), "Yes" if row['selected_for_final_training'] == 'True' else "No"]
        for row in results
    ], [1.8, 1.5, 1.3, 1.4, 1])
    checkpoint_figure(figdir / "model_comparison.png", "Training-only validation ranking; the final 3,000-review test has not been evaluated.")
    para("The selected models are " + " and ".join(run['selected_models']) + ". The fitted pipelines, including their trained vectorizers, are saved under outputs/phase2/models. The majority baseline has pooled validation accuracy " + f"{baseline['accuracy']:.2%}" + " and macro F1 " + fmt(baseline['report']['macro avg']['f1-score'], 3) + ".")
    for name, settings in run["chosen_settings"].items():
        para(name + ": selected " + settings['parameter'] + " = " + str(settings['value']) +
             "; convergence warnings across its selected configuration's folds: " + str(len(settings['convergence_warnings'])) + ".")
    for tuning in csv.DictReader((P2 / "tuning_results.csv").open()):
        if int(tuning['convergence_warnings']):
            para(tuning['model'] + " configuration " + tuning['parameter'] + " = " + tuning['value'] +
                 " reached the iteration limit in " + tuning['convergence_warnings'] +
                 " folds. Its scores describe that limited run; it was not the retained configuration for that algorithm.")
    for name, messages in run['refit_convergence_warnings'].items():
        if messages:
            para(name + " final-training convergence warning: " + " ".join(messages))
    checkpoint_figure(figdir / "validation_confusion_matrices.png", "Selected models: pooled out-of-fold confusion matrices on the 7,000 training reviews. These are validation matrices, not final test matrices.")
    para("Final testing is not part of this progress checkpoint. The original 1,000 lexicon reviews are available as a marked subset of the locked 30% test. Later, evaluate the selected ML models and lexicons on those exact same reviews; also report overall 3,000-review ML test results. If the professor requires a different comparison population, retain this split and document the requested revision before evaluating it.")

    page("17 Rubric progress project plan and remaining work")
    table(["Rubric area", "Progress through this checkpoint"], [
        ["Phase 1 exploration 20%", "Completed with attribute audit, descriptive tables, and eight charts."],
        ["Phase 1 preprocessing 20%", "Implemented and documented in Section 11."],
        ["Phase 1 modelling 5% and testing 5%", "Three lexicons studied; VADER/TextBlob evaluated on the same 1,000 reviews."],
        ["Phase 1 report 20% and presentation 30%", "Combined report and checkpoint slides prepared. Actual presentation, equal participation, and submission are not verified."],
        ["Phase 2 exploration/preprocessing 10% + 10%", "Full-file source and selected subset measured; rating-stratified split and leakage checks complete. Course coverage of representation remains unconfirmed."],
        ["Phase 2 training/modelling 10%", "All five algorithms compared; two selected and refitted. This is initial checkpoint modelling."],
        ["Phase 2 testing 10%", "Validation metrics available; final locked-test evaluation and shared lexicon comparison remain pending."],
        ["Phase 2 remaining areas", "Review-score enhancement 15%, local LLM tasks 10%, final report 15%, and final presentation 20% remain for later completion."],
    ], [2.4, 4.6])
    heading("Project plan", 2)
    table(["Work package", "Status", "Evidence or next step"], [
        ["Phase 1 exploration", "Complete", "Original exploration artifacts; verified December 1 2026"],
        ["Phase 1 cleaning and lexicons", "Complete locally", "phase1.py; saved predictions and metrics; Sections 11-13"],
        ["Phase 2 data and initial models", "Complete locally", "phase2.py; outputs/phase2; Sections 14-16"],
        ["Confirm course representation", "Pending", "Confirm TF-IDF or replace with the representation taught"],
        ["Final held-out testing", "Pending", "Run after model choices and comparison population are settled"],
        ["Review-score enhancement and LLM", "Later Phase 2", "Assignment steps 15-17; not implemented for Checkpoint 3"],
        ["Team presentation/submission", "Pending", "Team must present, supply actual meeting/contribution records, and submit peer evaluations"],
    ], [2.3, 1.3, 3.4])
    heading("Meeting register", 2)
    para("No meeting dates, attendance, assignments, or individual contributions were supplied for this update. The register remains blank; team members must enter their actual records. No weekly history or personal contribution has been invented.")
    table(["Date/time", "Attendees", "Subjects", "Assignments"], [["", "", "", ""]], [1.3, 1.9, 1.9, 1.9])
    heading("Reproducibility and references", 2)
    para("Use the commands in README.md and deliverables/Checkpoint3_Demo.md. Tests cover label/cleaning behaviour, preservation of the legacy evaluation set, deterministic splits, and exclusion of validation-only words from a fitted vocabulary. Source hashes and package versions are recorded in the run manifests. The full-file SHA256 is " + ds['input_sha256'] + ".")
    para("[2] Hutto, C. J., and Gilbert, E. (2014). VADER: A Parsimonious Rule-based Model for Sentiment Analysis of Social Media Text. https://github.com/cjhutto/vaderSentiment")
    para("[3] TextBlob documentation: Quickstart and sentiment analyzers. https://textblob.readthedocs.io/en/dev/quickstart.html and https://textblob.readthedocs.io/en/dev/api_reference.html#textblob.en.sentiments.PatternAnalyzer")
    para("[4] Baccianella, S., Esuli, A., and Sebastiani, F. (2010). SentiWordNet 3.0: An Enhanced Lexical Resource for Sentiment Analysis and Opinion Mining. https://nmis.isti.cnr.it/sebastiani/Publications/LREC10.pdf")
    para("[5] scikit-learn documentation, text feature extraction and supervised classifiers. https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction . Installed experiment version: " + run['packages']['scikit-learn'] + ".")
    para("[6] Professor Mayy Habayeb, COMP262 project assignment, references/assignment_brief.txt. Course coverage and presentation/submission completion are not inferred from code execution.")

DEST.mkdir(exist_ok=True)
stem = "Team2_AllBeauty_Checkpoint3_Report" if CHECKPOINT else "Team2_AllBeauty_Dataset_Exploration"
doc.save(DEST / (stem + ".docx"))
(DEST / (stem + ".md")).write_text("\n".join(md), encoding="utf-8")
print(DEST / (stem + ".docx"))
