# COMP262 Team 2: Checkpoint 3 walkthrough

Scope: Phase 1 evidence and initial Phase 2 modelling. Final Phase 2 testing, review-score enhancement, and local LLM tasks remain pending.

## Before the demonstration

Open the `NLP PROJECT` folder in VS Code and select its `.venv/bin/python` interpreter. Open the checkpoint report and PowerPoint from `deliverables`. Paste Terminal commands one at a time, without adding a prompt symbol.

Run `.venv/bin/python -m unittest test_phase1.py test_phase2.py`.

Expected: six tests pass. These cover label/cleaning behaviour, legacy evaluation preservation, deterministic splitting, and vocabulary leakage.

## Five-minute walkthrough

1. **0:00-0:40 — Dataset.** Show the report's dataset sections. Say: “We use Amazon All Beauty. Phase 1 used the 5-core file with 5,269 reviews. Phase 2 uses the full category file with 371,345 reviews. These are different data populations.”

2. **0:40-1:25 — Cleaning.** Open `phase1.py`, functions `clean_text`, `rating_label`, and `prepare`. Say: “We remove exact copies and empty review bodies, check ratings, remove HTML formatting, normalize Unicode and spacing, and keep sentiment cues. We do not fill in missing review text or ratings. Long reviews are flagged and retained.”

3. **1:25-2:10 — Phase 1 results.** Show `outputs/model_comparison.csv` and `outputs/figures/confusion_matrices.png`. Say: “Both lexicons evaluated the same 1,000 reviews. VADER has macro F1 about 0.484 and TextBlob about 0.443. The always-positive baseline has higher accuracy because 956 of these reviews are positive, so accuracy alone is misleading.”

4. **2:10-3:00 — Phase 2 preparation.** Open `outputs/phase2/data_summary.json`. Show the `split` block. Say: “The full file leaves 362,313 usable reviews after exact deduplication and removal of empty bodies. We selected 10,000, with 7,000 for training and 3,000 held out. The split follows original star-rating proportions. All original 1,000 lexicon reviews are preserved in test. No matching cleaned body crosses the split.”

5. **3:00-4:15 — Modelling.** Show `outputs/phase2/model_comparison.csv`, `tuning_results.csv`, and `figures/validation_confusion_matrices.png`. Say: “We use TF-IDF with words and word pairs, such as not good. Its course coverage is still to be confirmed. We compare all five assignment algorithms using three validation folds inside training. Vocabulary and class weights are learned separately in each fitting fold. Logistic Regression and SVM ranked highest by mean validation macro F1 and were fitted on the full training portion.”

6. **4:15-5:00 — Working code and next steps.** Run `.venv/bin/python phase2.py --train-only --representation tfidf` if time permits; it repeats the five-model comparison and prints the ranking. Say: “These are validation results, not final test results. We have not evaluated the locked 3,000 reviews. Next comes the shared lexicon/ML test comparison, followed by the required review-score enhancement and local Hugging Face tasks.”

Divide these topics among the actual attending members. Do not claim an individual implemented a component unless that accurately reflects the team's work.

## Reproduce the complete checkpoint

1. `.venv/bin/python -m unittest test_phase1.py test_phase2.py`
2. `.venv/bin/python phase1.py`
3. `.venv/bin/python explore_dataset.py`
4. `.venv/bin/python phase2.py --representation tfidf`
5. `.venv/bin/python scripts/build_exploration_report.py --checkpoint`
6. `.venv/bin/python scripts/validate_exploration.py --checkpoint`

Training requires the full data file already included in `data/raw`. The saved model pipelines include their fitted vectorizers.

## Questions to settle before final submission

- Confirm that TF-IDF is a representation taught in the course.
- Show the preserved 1,000-review comparison subset to the professor and confirm whether any additional comparison-population restriction is intended.
- Enter actual meeting records and weekly project-plan updates. Each member completes their own peer evaluation and participates in the presentation.
