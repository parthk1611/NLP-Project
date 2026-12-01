# All Beauty Sentiment Analysis

COMP262 Team 2

Phase 1 and Phase 2 through Checkpoint 3

Team 2  |  Professor Mayy Habayeb  |  December 1 2026

| Student name | Student ID |
| --- | --- |
| Rishi Goyal | 301361102 |
| Harsh Eary | 301419409 |
| Manav Chaudhary | 301344184 |
| Jasdish Singh | 301416987 |
| Parth Kevadiya | 301492239 |
| Steven Gong | 30124227 |

This report explores the full All Beauty 5-core file before sentiment modelling. It describes the attributes, review activity, text lengths, outliers, missing values, and several kinds of duplication. Raw counts are distinguished from an eligible comparison dataset containing one copy of each exact record with nonempty review text.

The strongest findings are the concentration of reviews in a few products, the predominance of five-star ratings, and repeated text attached to multiple product IDs. These patterns affect how representative and independent later model evaluations can be.

Sections 1-10 retain the Phase 1 exploration. Sections 11-13 document cleaning, the three lexicons considered, and the two implemented lexicon evaluations. Sections 14-17 cover the full-data sample and initial five-model comparison. Final Phase 2 test evaluation, review-score enhancement, and local LLM tasks are outside this checkpoint. Course coverage of the chosen text representation has not been confirmed.

## Contents

| Section | Page |
| --- | --- |
| 1 Dataset source and overall counts | 3 |
| 2 Attributes and missing values | 4 |
| 3 Distribution of reviews across products | 5 |
| 4 Reviews per product and per user | 6 |
| 5 Review lengths and outliers | 7 |
| 6 What review lengths reveal | 8 |
| 7 Duplicates and repeated text | 9 |
| 8 Time patterns and verified purchases | 10 |
| 9 Helpfulness votes variants and images | 11 |
| 10 Main findings and reproducibility | 12 |
| 11 Phase 1 preprocessing and feature choices | 13 |
| 12 Lexicon study and selected methods | 14 |
| 13 Phase 1 evaluation and conclusions | 15 |
| 14 Phase 2 full dataset and selected subset | 16 |
| 15 Sampling splitting and text representation | 17 |
| 16 Initial modelling and two selected models | 18 |
| 17 Rubric progress project plan and remaining work | 20 |

Sections 1-10: Phase 1 exploration; 11-13: Phase 1 preprocessing and lexicons; 14-16: Phase 2 data and modelling; 17: progress, plan, and remaining work.

## 1 Dataset source and overall counts

We use All_Beauty_5.json.gz from the Amazon Review Data 2018 collection published by Jianmo Ni and colleagues. The assignment assigns All Beauty to Team 2 and requires the small k-core subset for Phase 1. The publisher lists 5,269 reviews for this file; our downloaded file contains the same number [1].

The primary exploration describes all 5,269 raw records. To measure how obvious duplicates affect the findings, we also analyze 4,238 eligible records. This comparison first removes 1,027 exact duplicate copies, leaving 4,242 distinct records, and then excludes four remaining records with empty review text. It preserves long reviews and optional missing fields. No 1,000-review sample is used for this section.

| Measure | Raw file | Eligible comparison |
| --- | --- | --- |
| Review records | 5,269 | 4,238 |
| Distinct users | 991 | 990 |
| Distinct products | 85 | 85 |
| Mean star rating | 4.772 | 4.768 |
| Median star rating | 5 | 5 |
| Four or five stars | 94.53% | 94.41% |

![Figure 1 Rating counts before and after exact deduplication and exclusion of empty text](../outputs/exploration/figures/ratings.png)

Five-star ratings account for 4,649 raw reviews. Negative ratings (one or two stars) total 179, and three-star ratings total 109. The predominance of positive ratings remains after cleanup. A later comparison should therefore include metrics that give minority classes visibility rather than relying on accuracy alone.

## 2 Attributes and missing values

All 12 attributes are explored. Missing counts below refer to the original file. Nested dictionaries and image lists are preserved for auditing; they are not converted into sentiment input. The companion column_audit.json also records types, distinct nonmissing values, and the five most frequent values of every attribute.

| Attribute | Meaning | Missing | Distinct |
| --- | --- | --- | --- |
| asin | Product identifier used to group reviews | 0 | 85 |
| image | List of review image URLs | 5171 | 25 |
| overall | Customer rating from one to five stars | 0 | 5 |
| reviewText | Main customer review body | 5 | 1363 |
| reviewTime | Human-readable review date | 0 | 883 |
| reviewerID | Customer identifier used to group users | 0 | 991 |
| reviewerName | Displayed customer name | 0 | 905 |
| style | Variant attributes such as size or color | 645 | 408 |
| summary | Review title | 5 | 1011 |
| unixReviewTime | Review date as Unix timestamp | 0 | 883 |
| verified | Whether Amazon marks the purchase verified | 0 | 2 |
| vote | Recorded helpfulness votes as text | 4717 | 24 |

Product IDs, customer IDs, ratings, dates, verified flags, and displayed names are complete. Review text and titles each have five missing entries (0.095%). Variant details are absent from 645 records (12.24%), helpfulness votes from 4,717 (89.52%), and images from 5,171 (98.14%).

An absent vote field is treated as unrecorded, not as an observed zero. An absent image field indicates no image recorded in the file and does not invalidate the text. The 991 customer IDs correspond to 905 distinct displayed names; repeated names such as Amazon Customer make reviewerName unsuitable as a unique identifier.

The publisher labels the download 5-core, but the actual raw file has 32 product IDs with fewer than five reviews and one user ID with four reviews. The raw minimum is one review per product and four per user. This is already true before cleanup, so it cannot be explained solely by our duplicate removal. We report the observed counts rather than assuming a strict five-review invariant.

## 3 Distribution of reviews across products

We distinguish review share across product IDs from the frequency distribution of reviews per product. Review share asks which products dominate the dataset; the next section asks how many products have small or large review counts.

![Figure 2 Leading products and cumulative review concentration](../outputs/exploration/figures/product_concentration.png)

| Product ID | Eligible reviews | Mean rating |
| --- | --- | --- |
| B0012Y0ZG2 | 879 | 4.842 |
| B000URXP6E | 857 | 4.838 |
| B001OHV1H4 | 488 | 4.762 |
| B00006L9LC | 488 | 4.762 |
| B0009RF9DW | 392 | 4.941 |
| B000FI4S1E | 391 | 4.941 |
| B00W259T7G | 145 | 4.759 |
| B0010ZBORW | 49 | 4.041 |
| B001LNODUS | 33 | 4.030 |
| B019FWRG3C | 33 | 4.030 |

The top ten of 85 products account for 90.11% of raw reviews and 88.60% of eligible reviews. Product B0012Y0ZG2 has 1,794 raw records but only 879 eligible records. Its share falls from 34.05% to 20.74%, showing how exact duplication can exaggerate a product's apparent review activity.

The cumulative curves sort products from least to most reviewed. A curve far below the diagonal means that a small share of products contributes most reviews. Therefore, conclusions drawn from all review rows predominantly describe the heavily reviewed products, and should not be presented as equally representative of all 85 products.

## 4 Reviews per product and per user

![Figure 3 Frequency of review activity per product and per user with a logarithmic user-count axis](../outputs/exploration/figures/entity_distributions.png)

| Measure | Raw | Eligible |
| --- | --- | --- |
| Per product mean | 61.99 | 49.86 |
| Per product median | 6.00 | 5.00 |
| Per product minimum | 1.00 | 1.00 |
| Per product maximum | 1,794.00 | 879.00 |
| Per user mean | 5.32 | 4.28 |
| Per user median | 5.00 | 4.00 |
| Per user minimum | 4.00 | 3.00 |
| Per user maximum | 12.00 | 11.00 |

Eligible product counts are strongly skewed: the mean is 49.86 reviews, while the median is five. Seventeen products have only one eligible review, and 34 have fewer than five. The maximum is 879. Large values are not deleted as outliers because they are a real feature of review concentration, not proof of corrupt records.

User activity is much less dispersed. In the raw file, 764 of 991 users have exactly five reviews; after cleanup, 754 of 990 users have exactly four. Eligible user counts range from three to 11, with a median of four and mean of 4.28. These counts represent rows attached to an ID, and repeated cross-product text means they do not necessarily represent that many independently written opinions.

All frequency tables are exported, so the graph can be checked against exact counts. For example, the raw user distribution is 1 user with four reviews, 764 with five, 191 with six, 13 with seven, 9 with eight, 9 with ten, 2 with eleven, and 2 with twelve.

## 5 Review lengths and outliers

Lengths use the main review body after HTML entity decoding, removal of markup, Unicode NFC normalization, and whitespace normalization. Word count means whitespace-separated tokens; punctuation remains attached to tokens and is not counted separately. Character counts include spaces in the normalized text. Raw length averages exclude five missing bodies, rather than treating missing text as a zero-word review.

![Figure 4 Full length range and a closer view of the shorter reviews](../outputs/exploration/figures/review_lengths.png)

| Length measure | Raw nonempty words | Eligible words | Eligible characters |
| --- | --- | --- | --- |
| Mean | 37.56 | 38.47 | 205.64 |
| Median | 21.00 | 21.00 | 114.00 |
| Minimum | 1.00 | 1.00 | 2.00 |
| 25th percentile | 8.00 | 8.00 | 43.00 |
| 75th percentile | 44.00 | 45.00 | 232.75 |
| 95th percentile | 136.85 | 140.00 | 750.45 |
| Maximum | 962.00 | 962.00 | 5,163.00 |

The eligible mean of 38.47 words exceeds the median of 21, indicating a right tail of detailed reviews. The first and third quartiles are 8 and 45 words; their difference is 37. The upper outlier fence is 45 + 1.5 x 37 = 100.5 words. The lower fence is -47.5, so there are no lower-length outliers under this rule.

There are 359 reviews above the upper fence (8.47%). These are flagged, retained, and available for inspection. The longest review is source record 5086, with 962 words and 5,163 characters; inspection shows a detailed product discussion. Length alone does not justify deleting it.

## 6 What review lengths reveal

![Figure 5 Length differs across rating groups and three-star reviews have the largest median](../outputs/exploration/figures/length_by_rating.png)

| Stars | Reviews | Mean words | Median words |
| --- | --- | --- | --- |
| 1 | 92 | 35.77 | 26 |
| 2 | 52 | 84.42 | 69 |
| 3 | 93 | 111.57 | 95 |
| 4 | 272 | 70.59 | 56 |
| 5 | 3729 | 33.73 | 20 |

Three-star reviews have a median of 95 words and mean of 111.57, compared with a five-star median of 20 and mean of 33.73. This suggests that middling ratings in this subset often carry more explanation or mixed experiences. It does not establish why customers chose their ratings, and the smaller three-star group contains only 93 eligible reviews.

The Spearman rank correlation between word count and star rating is -0.255. This is a modest negative association, not evidence that longer writing causes lower ratings. Repeated review text, product mix, and customer overlap limit independence.

At the short end, 87 eligible reviews contain one word and 790 contain five words or fewer (18.64%). Such reviews offer little context. Brief statements can still express sentiment, so they are retained rather than removed using an arbitrary minimum length.

Review titles are much shorter: among 4,234 nonmissing eligible titles, the median is two words, the mean is 4.17, and the maximum is 27. There are 1,252 titles matching rating templates such as Five Stars. This finding supports using the review body rather than rating-revealing titles in later sentiment analysis.

## 7 Duplicates and repeated text

Duplicate counts below use different definitions and overlap; they must not be added together. Exact duplicates refer to all original attributes and are counted in the raw file. The remaining definitions describe the 4,238 eligible records. For text comparison, normalized bodies are case-folded; punctuation is retained.

| Definition | Measured result |
| --- | --- |
| Extra copies of an identical full record | 1,027 raw records across 991 groups |
| Distinct normalized nonempty bodies | 1,356 among 4,238 eligible records |
| Extra occurrences of normalized text | 2,882 eligible records |
| Extra rows for the same user and product | 150 eligible records |
| Extra rows for the same user, rating, and text | 2,862 eligible records |
| Same user, rating, and text under multiple products | 968 groups containing 3,806 records |
| Repeated user, rating, and text with one date | 976 of 977 repeated groups |

Exact full-record copies have no additional attribute information, so one copy is retained for the eligible comparison. However, repeated text alone is not automatically removed: short phrases can legitimately recur, and the same text can be associated with different product IDs, dates, or ratings.

| Source record | Product ID | Stars | Review date |
| --- | --- | --- | --- |
| 1 | B0000530HU | 5 | 09 1, 2016 |
| 1262 | B000FTYALG | 5 | 09 1, 2016 |

The example above has the same user, body text, rating, and date but different product IDs. It illustrates why full-record deduplication does not remove all repeated opinions. Shared or variant-related review aggregation is a possible explanation, but the review file alone does not confirm its cause; the pattern should not be labelled spam without additional evidence.

Repeated text can overweight an opinion and make row-level results look more independent than they are. The 1,356 distinct normalized texts are not necessarily 1,356 distinct people or sentiment labels. Future evaluation can supplement the required random review sample with a unique-text or grouped analysis and clearly report the different unit of analysis.

## 8 Time patterns and verified purchases

Eligible reviews range from 2004-09-21 to 2018-08-23. All human-readable review dates parse successfully and match their Unix timestamps. The file is a historical subset, not a measure of current All Beauty products or customer sentiment.

![Figure 6 Review volume and mean rating by year in the eligible comparison](../outputs/exploration/figures/time_patterns.png)

| Year | Eligible reviews | Mean rating |
| --- | --- | --- |
| 2013 | 617 | 4.864 |
| 2014 | 640 | 4.883 |
| 2015 | 828 | 4.934 |
| 2016 | 1001 | 4.931 |
| 2017 | 658 | 4.719 |
| 2018 | 364 | 3.753 |

The largest annual volume is 1,001 reviews in 2016. The mean rating decreases from 4.931 in 2016 to 3.753 in 2018. The 2018 data stop in August, so its review count is not a full-year count. Annual rating changes may reflect different products and reviewers; they are descriptive patterns rather than a demonstrated decline in product quality.

Verified purchases account for 4,280 raw reviews (81.23%) and 3,438 eligible reviews (81.12%). In the eligible set their mean rating is 4.813, compared with 4.578 for the 800 unverified reviews. Verification indicates purchase status recorded by Amazon, not that a review is objectively correct or free of bias.

## 9 Helpfulness votes variants and images

![Figure 7 Recorded helpfulness votes and the variant fields available in style dictionaries](../outputs/exploration/figures/votes_style.png)

Helpfulness votes are recorded for 438 eligible reviews (10.33%). Among these, the median is three votes, the mean is 12.42, and the maximum is 1,341. The large gap between median and mean comes from a long upper tail. The Spearman correlation between recorded vote count and rating is only 0.043; this near-zero relationship applies to the subset with recorded votes, not to all reviews.

Variant dictionaries appear in 3,606 eligible records (85.09%). Size is present in 3,394 reviews, Color in 304, Style Name in 40, Design in 21, Flavor in 12, and Scent Name in nine. A review can have multiple fields, so these counts overlap. The file does not supply a complete product-name or brand catalogue; product comparisons therefore use ASINs without inventing product descriptions.

![Figure 8 Rating-label proportions by verification and the sparse availability of review images](../outputs/exploration/figures/verified_images.png)

Only 78 eligible reviews contain image lists (1.84%): 62 contain one image, 12 contain two, and four contain three. Their mean rating is 4.590, compared with 4.772 for reviews without images recorded. This small, self-selected image group cannot establish that image attachment causes lower satisfaction.

## 10 Main findings and reproducibility

### Conclusions from dataset exploration

The full subset has 5,269 records across 85 products and 991 users. Exact deduplication and exclusion of empty bodies leave 4,238 eligible records; raw and eligible denominators must remain separate.

Ratings are strongly positive: 94.53% of raw reviews and 94.41% of eligible reviews have four or five stars. Minority ratings need explicit attention in later evaluation.

Review activity is concentrated: the top ten products contribute 88.60% of eligible reviews. Product count averages conceal a much smaller median of five reviews.

Review lengths have a long right tail. The median is 21 words; 359 detailed reviews exceed the IQR fence and are retained. Three-star reviews have substantially longer median bodies than five-star reviews.

Exact duplicates are only part of the repetition problem. Same-user text and ratings recur across multiple product IDs, and the published 5-core label does not guarantee an observed five-review minimum in the raw file.

Optional metadata are sparse, especially votes and images. Differences by year or metadata describe associations in this historical subset and do not establish causation or represent current Amazon reviews.

### How to reproduce this section

Run explore_dataset.py with the project's .venv interpreter. It analyzes the entire provided file and saves the detailed JSON summary, every-column audit, product and user statistics, exact frequency tables, longest-review records, repeated-review groups, and eight charts under outputs/exploration. It does not train or evaluate sentiment models. Shared loader and text-cleaning functions are imported from phase1.py.

The input file remains unchanged. Its SHA256 checksum is 4a6b1eb40c4f58328f3f34181a6ef00f8e3423d801128617cc408a83c9bd0027. This identifies the exact file used for the reported counts. Figures with logarithmic axes or omitted plot outliers are labelled; no review is removed just to improve a graph.

### References

[1] Ni, J., Li, J., and McAuley, J. (2019). Justifying recommendations using distantly-labeled reviews and fine-grained aspects. Proceedings of EMNLP-IJCNLP, 188-197. Dataset page: https://nijianmo.github.io/amazon/index.html. All Beauty 5-core review file downloaded October 8 2026. Paper: https://aclanthology.org/D19-1018/.

All numerical findings and charts in this section were computed from the downloaded review file. The report describes Section 1 of Phase 1; preprocessing choices and lexicon-model results belong in the later project sections.

## 11 Phase 1 preprocessing and feature choices

| Operation | Implementation and reason |
| --- | --- |
| Exact duplicates | Remove 1,027 repeated full records, keeping the first copy. Source line numbers remain available. |
| Missing review bodies | Exclude four empty bodies after deduplication. Five empty bodies existed before deduplication. |
| Ratings | Require a rating from 1 to 5; no invalid ratings were found. Map 1-2 to Negative, 3 to Neutral, and 4-5 to Positive. |
| Text cleaning | Decode HTML entities, remove HTML tags, normalize Unicode NFC, collapse repeated whitespace, and trim ends. |
| Sentiment cues | Preserve capitalization, punctuation, contractions, and negation. Do not stem, lemmatize, or remove stop words for the lexicons. |
| Outliers | Retain the 359 long reviews beyond the 100.5-word IQR fence; length alone does not make a review invalid. |
| Missing optional fields | Leave absent votes, images, titles, and variants missing. No text, votes, ratings, or other values were imputed. |
| Input and target | Use reviewText as input and derive labels from overall. Product/user identifiers are for auditing, not sentiment features. |
| Review titles | Do not merge summary into the input: 1,252 eligible titles explicitly state star labels such as Five Stars. |

Example: <p>NOT good!!!</p>  I don't like it &amp; won't buy. becomes NOT good!!! I don't like it & won't buy. Cleaning removes formatting while retaining negative meaning and emphasis. The eligible output contains 4,238 rows. The original compressed data remain unchanged.

## 12 Lexicon study and selected methods

| Method | How it works | Decision |
| --- | --- | --- |
| VADER | Uses a sentiment lexicon plus rules for negation, emphasis, punctuation, and capitalization. Returns a normalized compound score. | Selected: directly handles sentiment cues retained by our light cleaning. |
| TextBlob | Its default PatternAnalyzer produces lexicon-based polarity in [-1, 1] and subjectivity in [0, 1]. | Selected: provides a simple contrasting polarity baseline without fitting on our labels. |
| SentiWordNet | Assigns positive, negative, and objective scores to WordNet synsets; different senses can have different scores. | Studied, not implemented: using it requires additional choices for word senses, part of speech, and review-level aggregation. |

The selection is based on implementation suitability and contrasting scoring behaviour, not a claim that the two packages always outperform SentiWordNet. Their lexical knowledge predates this dataset evaluation; no model is trained on the 1,000 evaluation labels. Sources [2]-[4] describe the methods.

### Recorded decision rules

VADER: compound >= 0.05 is Positive; <= -0.05 is Negative; otherwise Neutral. TextBlob: polarity >= 0.10 is Positive; <= -0.10 is Negative; otherwise Neutral. The TextBlob threshold is an explicit project heuristic, not a universal TextBlob default. These existing thresholds were not tuned using Phase 2 validation or test results.

Both methods receive the same cleaned review bodies. Exactly 1,000 eligible reviews are sampled without replacement with random seed 262. This is a simple random sample, not a stratified sample: 23 Negative, 21 Neutral, and 956 Positive labels. Ratings are proxies for sentiment and may disagree with mixed or aspect-specific language.

## 13 Phase 1 evaluation and conclusions

| Method | Accuracy | Macro precision | Macro recall | Macro F1 |
| --- | --- | --- | --- | --- |
| VADER | 90.40% | 0.455 | 0.544 | 0.484 |
| TextBlob | 81.40% | 0.464 | 0.571 | 0.443 |
| Majority baseline | 95.60% | 0.319 | 0.333 | 0.326 |

![Phase 1 confusion matrices on the same 1,000 sampled reviews; rows are rating labels and columns are predictions.](../outputs/figures/confusion_matrices.png)

VADER correctly identifies 14/23 negative, 2/21 neutral, and 888/956 positive reviews. TextBlob identifies 6/23 negative, 13/21 neutral, and 795/956 positive reviews. VADER has the stronger macro F1 overall, while TextBlob recognizes more neutral reviews at the recorded thresholds. Always predicting Positive obtains 95.6% accuracy but only 0.326 macro F1. Therefore accuracy alone cannot establish useful minority-class performance.

These results evaluate agreement with rating-derived labels. Repeated text remains inside the sample, including legitimate recurring short phrases and cross-product repetition. They are not independent human sentiment annotations or proof of general performance across Amazon categories.

## 14 Phase 2 full dataset and selected subset

Phase 2 uses the full All Beauty category file from the same Amazon Review Data 2018 collection, downloaded December 1 2026. It is separate from the 5-core file used in Phase 1. We selected 10,000 reviews to exceed the required minimum of 2,000 while keeping a five-algorithm experiment manageable on the local computer.

| Measure | Full raw file | Eligible full file | Selected subset |
| --- | --- | --- | --- |
| Rows | 371,345 | 362,313 | 10,000 |
| Users | 324,038 | 323,684 | 9,627 |
| Products | 32,586 | 32,571 | 4,107 |
| Mean rating | 4.112 | 4.108 | 4.108 |
| Median review words | 22.0 | 22.0 | 24.0 |

The full file contains 8,632 exact duplicate extras and 403 empty review bodies. Removing exact copies and the 400 remaining empty bodies leaves 362,313 usable reviews; invalid ratings: 0. The same sentiment-preserving cleaning is reused. Full-file optional-field missingness is recorded in outputs/phase2/column_audit.json; no missing values are invented.

There are 45,319 extra occurrences of case-folded cleaned text in the eligible full file. New modelling rows retain one representative per such text. The original 1,000 Phase 1 evaluation rows remain intact even where they share text, preserving comparability. The full eligible length fence is 103.0 words; 884 selected long-review flags are retained, not removed.

In the selected subset, reviews per product have median 1, mean 2.43, and maximum 236; reviews per user have median 1, mean 1.04, and maximum 4. The selected-column audit covers every original field, including missing optional values and common values. Exact product/user tables and review-length summaries by rating are saved in outputs/phase2.

![Phase 2 sentiment counts and original-rating proportions. Class imbalance remains; stratification preserves proportions rather than balancing classes.](../outputs/phase2/figures/data_split.png)

## 15 Sampling splitting and text representation

Rating-proportional 10,000-review sample; preserve original 1,000 lexicon reviews in the 30% test set; sample remaining rows within ratings. New rows use one representative per case-folded cleaned body; all legacy body matches are excluded from training.

All 1,000 legacy reviews were matched by customer ID, product ID, rating, and cleaned body to full-file source rows. They are pinned within the 3,000-review test set. Additional test rows and the 7,000 training rows are sampled within star ratings using seed 262. Integer rating quotas use proportional allocation, with rounding to the required totals. This is a constrained rating-stratified split, not an unconstrained random split.

| Stars | Training | Locked test | Selected total |
| --- | --- | --- | --- |
| 1 | 745 | 319 | 1064 |
| 2 | 384 | 165 | 549 |
| 3 | 559 | 239 | 798 |
| 4 | 995 | 427 | 1422 |
| 5 | 4317 | 1850 | 6167 |

Audit: training/test source-row overlap = 0; case-folded cleaned-body overlap = 0; repeated training texts = 0. The test set retains 306 repeated-body extras from the legacy sample. That makes the review-row test less independent than a unique-text evaluation. Matching text is completely excluded from training and validation folds.

Implemented representation: TF-IDF. This is an explicit implementation choice for the initial checkpoint; confirmation that it was covered in the course remains pending. The pipeline lowercases tokens, preserves negation words, includes individual words and two-word phrases, keeps terms appearing in at least two fitting reviews, and caps the vocabulary at 5,000 features. No stop-word list is used. Apostrophes remain inside tokens. Punctuation and case remain in the stored cleaned review for lexicon use, although the machine-learning tokenizer normalizes case and omits punctuation symbols.

TF-IDF combines log-scaled term frequency with inverse document frequency and L2 normalization. It downweights terms appearing throughout the fitting data. The phrase not good can be a separate feature from good. Vocabulary and document frequencies are fitted inside each training fold; validation and locked test reviews cannot contribute terms or IDF values.

The full dataset is less skewed than the Phase 1 subset, but the selected 10,000 still contain 1,613 Negative, 798 Neutral, and 7,589 Positive labels. Each fitting fold calculates class-balanced sample weights: n_samples / (n_classes * class_count). The same weighting policy is supplied to all five algorithms. No resampling or synthetic text is used. Weights for a fold are calculated only from its fitting labels.

## 16 Initial modelling and two selected models

The five candidates are Logistic Regression, linear SVM, Multinomial Naive Bayes, Gradient Boosting, and an MLP. Each uses the same representation and three rating-stratified cross-validation folds within the 7,000 training reviews. Every review receives one out-of-fold prediction per configuration. Only training-fold labels determine weights and fitted parameters.

| Algorithm | Two configurations compared |
| --- | --- |
| Logistic Regression | C = 0.5 and 2.0; maximum 1,000 iterations |
| Linear SVM | C = 0.5 and 2.0; maximum 5,000 iterations |
| Multinomial Naive Bayes | alpha = 0.1 and 1.0 |
| Gradient Boosting | 50 and 100 estimators; maximum tree depth 2 |
| MLP | alpha = 0.0001 and 0.01; one hidden layer of 64 units; maximum 200 iterations |

For each algorithm, retain the configuration with the highest mean fold macro F1. Rank the five retained configurations by that same metric, then refit the first two on all 7,000 training reviews. This is a small initial tuning comparison. The validation data are reused for configuration and algorithm selection, so the reported validation scores are selection results, not unbiased final test estimates.

| Algorithm | Mean fold macro F1 | Pooled accuracy | Pooled macro F1 | Selected |
| --- | --- | --- | --- | --- |
| Logistic Regression | 0.620 | 78.50% | 0.620 | Yes |
| SVM | 0.606 | 79.83% | 0.606 | Yes |
| Naive Bayes | 0.602 | 78.61% | 0.602 | No |
| MLP | 0.588 | 80.83% | 0.588 | No |
| Gradient Boosting | 0.554 | 69.19% | 0.554 | No |

![Training-only validation ranking; the final 3,000-review test has not been evaluated.](../outputs/phase2/figures/model_comparison.png)

The selected models are Logistic Regression and SVM. The fitted pipelines, including their trained vectorizers, are saved under outputs/phase2/models. The majority baseline has pooled validation accuracy 75.89% and macro F1 0.288.

Logistic Regression: selected C = 0.5; convergence warnings across its selected configuration's folds: 0.

SVM: selected C = 0.5; convergence warnings across its selected configuration's folds: 0.

Naive Bayes: selected alpha = 0.1; convergence warnings across its selected configuration's folds: 0.

Gradient Boosting: selected n_estimators = 100; convergence warnings across its selected configuration's folds: 0.

MLP: selected alpha = 0.0001; convergence warnings across its selected configuration's folds: 0.

MLP configuration alpha = 0.01 reached the iteration limit in 3 folds. Its scores describe that limited run; it was not the retained configuration for that algorithm.

![Selected models: pooled out-of-fold confusion matrices on the 7,000 training reviews. These are validation matrices, not final test matrices.](../outputs/phase2/figures/validation_confusion_matrices.png)

Final testing is not part of this progress checkpoint. The original 1,000 lexicon reviews are available as a marked subset of the locked 30% test. Later, evaluate the selected ML models and lexicons on those exact same reviews; also report overall 3,000-review ML test results. If the professor requires a different comparison population, retain this split and document the requested revision before evaluating it.

## 17 Rubric progress project plan and remaining work

| Rubric area | Progress through this checkpoint |
| --- | --- |
| Phase 1 exploration 20% | Completed with attribute audit, descriptive tables, and eight charts. |
| Phase 1 preprocessing 20% | Implemented and documented in Section 11. |
| Phase 1 modelling 5% and testing 5% | Three lexicons studied; VADER/TextBlob evaluated on the same 1,000 reviews. |
| Phase 1 report 20% and presentation 30% | Combined report and checkpoint slides prepared. Actual presentation, equal participation, and submission are not verified. |
| Phase 2 exploration/preprocessing 10% + 10% | Full-file source and selected subset measured; rating-stratified split and leakage checks complete. Course coverage of representation remains unconfirmed. |
| Phase 2 training/modelling 10% | All five algorithms compared; two selected and refitted. This is initial checkpoint modelling. |
| Phase 2 testing 10% | Validation metrics available; final locked-test evaluation and shared lexicon comparison remain pending. |
| Phase 2 remaining areas | Review-score enhancement 15%, local LLM tasks 10%, final report 15%, and final presentation 20% remain for later completion. |

### Project plan

| Work package | Status | Evidence or next step |
| --- | --- | --- |
| Phase 1 exploration | Complete | Original exploration artifacts; verified December 1 2026 |
| Phase 1 cleaning and lexicons | Complete locally | phase1.py; saved predictions and metrics; Sections 11-13 |
| Phase 2 data and initial models | Complete locally | phase2.py; outputs/phase2; Sections 14-16 |
| Confirm course representation | Pending | Confirm TF-IDF or replace with the representation taught |
| Final held-out testing | Pending | Run after model choices and comparison population are settled |
| Review-score enhancement and LLM | Later Phase 2 | Assignment steps 15-17; not implemented for Checkpoint 3 |
| Team presentation/submission | Pending | Team must present, supply actual meeting/contribution records, and submit peer evaluations |

### Meeting register

No meeting dates, attendance, assignments, or individual contributions were supplied for this update. The register remains blank; team members must enter their actual records. No weekly history or personal contribution has been invented.

| Date/time | Attendees | Subjects | Assignments |
| --- | --- | --- | --- |
|  |  |  |  |

### Reproducibility and references

Use the commands in README.md and deliverables/Checkpoint3_Demo.md. Tests cover label/cleaning behaviour, preservation of the legacy evaluation set, deterministic splits, and exclusion of validation-only words from a fitted vocabulary. Source hashes and package versions are recorded in the run manifests. The full-file SHA256 is 66d097329410e84acdd58786dcfddba6cefa730e813613cc1128bf023d0bf80c.

[2] Hutto, C. J., and Gilbert, E. (2014). VADER: A Parsimonious Rule-based Model for Sentiment Analysis of Social Media Text. https://github.com/cjhutto/vaderSentiment

[3] TextBlob documentation: Quickstart and sentiment analyzers. https://textblob.readthedocs.io/en/dev/quickstart.html and https://textblob.readthedocs.io/en/dev/api_reference.html#textblob.en.sentiments.PatternAnalyzer

[4] Baccianella, S., Esuli, A., and Sebastiani, F. (2010). SentiWordNet 3.0: An Enhanced Lexical Resource for Sentiment Analysis and Opinion Mining. https://nmis.isti.cnr.it/sebastiani/Publications/LREC10.pdf

[5] scikit-learn documentation, text feature extraction and supervised classifiers. https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction . Installed experiment version: 1.8.0.

[6] Professor Mayy Habayeb, COMP262 project assignment, references/assignment_brief.txt. Course coverage and presentation/submission completion are not inferred from code execution.
