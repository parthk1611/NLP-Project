# COMP262 Team 2 All Beauty

The current package covers Phase 1 and the initial Phase 2 modelling needed for Checkpoint 3. It includes a combined report, slides, data audits, five-algorithm validation, and two fitted models. Final Phase 2 test evaluation, review-score enhancement, and the local LLM tasks remain for later work.

## Checkpoint 3 deliverables

- `deliverables/Team2_AllBeauty_Checkpoint3_Report.docx`: combined report, with Phase 1 exploration retained and Phase 2 progress appended.
- `deliverables/Team2_AllBeauty_Checkpoint3_Report.md`: report text and figure links.
- `deliverables/Team2_AllBeauty_Checkpoint3.pptx`: presentation for the progress demonstration.
- `deliverables/Checkpoint3_Demo.md`: exact commands and a short demonstration walkthrough.
- `phase2.py`: full-category data preparation and five-model comparison.
- `outputs/phase2/model_comparison.csv`: training-only validation results and the two selected algorithms.
- `outputs/phase2/models/`: fitted Logistic Regression and SVM pipelines.

## Run Checkpoint 3

Paste one command at a time in the project terminal. The existing `.venv` contains the required packages.

1. `.venv/bin/python -m unittest test_phase1.py test_phase2.py`
2. `.venv/bin/python phase1.py`
3. `.venv/bin/python explore_dataset.py`
4. `.venv/bin/python phase2.py --representation tfidf`
5. `.venv/bin/python scripts/build_exploration_report.py --checkpoint`
6. `.venv/bin/python scripts/validate_exploration.py --checkpoint`

To repeat only the model comparison using the existing split, run `.venv/bin/python phase2.py --train-only --representation tfidf`. To prepare data without training, run `.venv/bin/python phase2.py --prepare-only`.

Phase 2 uses `data/raw/All_Beauty.json.gz` (371,345 raw reviews), downloaded from `http://jmcauley.ucsd.edu/data/amazon_v2/categoryFiles/All_Beauty.json.gz`. The source page is <https://nijianmo.github.io/amazon/index.html>. The prepared sample contains 10,000 reviews: 7,000 training and 3,000 locked test, with proportional allocation by the original star rating. All original 1,000 Phase 1 evaluation reviews are matched into the test set. New modelling rows use one representative per case-folded cleaned body, and no such text crosses training/test or validation folds.

TF-IDF is the documented initial implementation choice; its coverage in the course has not been confirmed. The same representation, fold-local balanced sample weights, and three validation folds are used for all five algorithms. Two configurations per algorithm are compared. The top two by mean fold macro F1 are refitted on all training data. Validation results after selection are not final test estimates. The locked test is not scored at this checkpoint, and its original 1,000-review subset is preserved for the later lexicon comparison. No presentation, peer evaluation, or LMS submission has been performed on behalf of team members.

## Run Section 1 in VS Code

1. Open this folder in VS Code.
2. Open `explore_dataset.py`.
3. Use **Python: Select Interpreter** and choose this folder's `.venv/bin/python`.
4. Click **Run Python File**. The terminal prints the exploration findings; eight charts and detailed tables are saved in `outputs/exploration`.

The existing local environment is configured and has been used successfully. In the VS Code terminal, you can also run `.venv/bin/python explore_dataset.py`.

## Fresh setup on another computer

Use Python 3.13 to match the verified environment. Paste one command at a time in a terminal opened in this folder:

1. `python3 -m venv .venv`
2. `source .venv/bin/activate`
3. `python -m pip install -r requirements.txt`
4. `python explore_dataset.py`

The package installation requires a working Internet connection. The supplied dataset is already in `data/raw/All_Beauty_5.json.gz`, so running the analysis after setup does not require downloading data or an NLP corpus.

## Files

- `explore_dataset.py`: explores the full subset without running sentiment models; reuses the loader and cleaning functions in `phase1.py`.
- `phase1.py`: the previously implemented Phase 1 lexicon pipeline. Running this file also evaluates VADER and TextBlob on 1,000 reviews.
- `deliverables/Team2_AllBeauty_Dataset_Exploration.docx`: editable Section 1 report.
- `deliverables/Team2_AllBeauty_Dataset_Exploration.md`: report text and chart links.
- `outputs/exploration`: detailed Section 1 results and charts.
- `references/amazon_dataset_page.html`: retained publisher page.

## Interpretation

Raw means all 5,269 original records. Eligible means one copy of each exact full record with a valid rating and nonempty review body: 4,238 records. Report text lengths are measured after light normalization; missing review bodies are excluded from length averages. Repeated text across different products is audited separately and is not automatically discarded.

The publisher calls the file 5-core, but the measured raw minimum is one review per product and four per user. Do not assume that all observed entities satisfy a five-review minimum. The input hash is recorded in the exploration summary.

Team names and IDs in the report follow the information supplied by the team. Meeting records remain blank and are not invented.

## Validation

Run `.venv/bin/python -m unittest test_phase1.py` for shared preprocessing checks, and `.venv/bin/python scripts/validate_exploration.py` to verify the resulting counts, frequency tables, checksums, and charts against the source file.

To rebuild the Word report after rerunning exploration, use `scripts/build_exploration_report.py` with an environment that has `python-docx` installed. The analysis requirements above do not include document-authoring dependencies.
