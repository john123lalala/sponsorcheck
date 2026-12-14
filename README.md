# SponsorCheck

**Does this job posting exclude candidates who need visa sponsorship?**
CS 441 (Applied Machine Learning, Fall 2026) final project — Xin Zhang (xinz13).

SponsorCheck reads a U.S. job posting and predicts whether it excludes people who need visa sponsorship
(no sponsorship now or in the future; U.S. citizenship, permanent residency or "U.S. person" status required;
or a security clearance required). We compare a hand-written keyword rule, TF-IDF + logistic regression, and a
fine-tuned DistilBERT, evaluated on a test set of 201 postings from 42 companies that we collected and labeled by hand.

## Results (test set: 201 postings, 75 excluded; companies unseen in training)

| Model | Val F1 | Test precision | Test recall | Test F1 |
|---|---|---|---|---|
| Keyword rule | 0.915 | 0.933 | 0.933 | **0.933** |
| TF-IDF + logistic regression | 0.893 | 0.971 | 0.880 | 0.923 |
| TF-IDF + LR on full text (ablation) | 0.500 | 0.909 | 0.667 | 0.769 |
| DistilBERT, tuned on validation | **0.990** | 0.935 | 0.773 | 0.847 |

DistilBERT is best on validation but worst on new companies; see the report for the error analysis.
Video (4 min): https://youtu.be/nndkG4lMR74 · Report: `report/SponsorCheck_Final_Report.pdf`.
Full tables: `results/report_tables.md`; figures: `figures/`.

## Pipeline

| Step | File | Where it runs |
|---|---|---|
| 1. Collect test candidates from 47 chosen companies' career boards | `collect_test.py` | laptop |
| 2. Collect training postings (excluding test companies) | `collect.py --exclude data/test_pool.csv` | laptop |
| 3. Label (test: full text, by hand; training snippets) | `label.py --test`, `label.py --second`, `label.py` | laptop |
| 4. Keyword rule + TF-IDF, writes model inputs for DistilBERT | `baseline.py` | laptop (CPU) |
| 5. Fine-tune DistilBERT with a validation search (lr × class weighting × 3 seeds) | `distilbert_colab_v2.ipynb` | Google Colab (GPU) |
| 6. Final tables, ablation, breakdowns, figures | `experiments.py` | laptop (CPU) |

```
pip install requests pandas beautifulsoup4 scikit-learn matplotlib
python collect_test.py
python collect.py --exclude data/test_pool.csv
python label.py --test
python baseline.py
# run distilbert_colab_v2.ipynb on Colab, put its 3 output CSVs in results/
python experiments.py
```

Job postings change daily, so re-running steps 1–2 returns different postings; the data used in the report is in `data/`.

## Data card

**Sources.** Posting URLs from the SimplifyJobs
[Summer2027-Internships](https://github.com/SimplifyJobs/Summer2027-Internships) and
[New-Grad-Positions](https://github.com/SimplifyJobs/New-Grad-Positions) lists (`listings.json`); posting text from the
public job-board APIs of Greenhouse, Lever, Ashby and SmartRecruiters. Collected on December 9, 2026. The posting text
belongs to the respective companies and is included here only for research and education.

**Label definition.** `1` = the posting excludes people who need sponsorship: no sponsorship (including "now or in the
future" and "authorized to work … on an ongoing / permanent basis"), U.S. citizenship / green card / "U.S. person"
required (e.g. ITAR), or a security clearance (including the ability to obtain one) required. `0` = sponsorship offered,
CPT/OPT accepted, only "authorized to work in the U.S.", export-control clauses that leave a license path open,
nationality-specific rules (EAR country groups, NDAA §3112), "may require …", clearance only preferred, equal-opportunity
boilerplate, or no statement at all.

| File | Rows | Content |
|---|---|---|
| `data/train_pool.csv` | 1,386 postings, 680 companies | `company, title, locations, url, ats, snippet, label, label_source, text`. 797 postings without any work-authorization sentence were labeled 0 automatically (`no_mention_auto0`); 589 postings (358 distinct statements) were labeled with LLM assistance under the definition above (`ai_label`). 300 are labeled 1. |
| `data/test_pool.csv` | 208 candidates from 42 companies; 201 labeled | `company, board, ats, title, location, url, label, hard_case, label2, notes, text`. All labels assigned by hand from the full text; `hard_case = y` marks indirect or look-alike wording (42); `label2` was reserved for a second annotator (not completed). 75 labeled 1. |
| `data/label_corrections.csv` | 5 | Test labels changed during the consistency review, with the reason. |
| `data/spotcheck_train_labels.csv` | 40 | Random LLM training labels sampled for a hand check (not completed). |
| `data/prepared_train.csv`, `data/prepared_test.csv` | | Model inputs (job title + work-authorization sentences) and the company-level train/val split. |

**Splits.** Training and validation are split by company (85/15, seed 42). No test company appears in training
(checked by company name and job-board ID).

**Known limitations.** Only companies using the four supported job boards (not e.g. Workday) are covered. Most test
exclusions (64 of 75) come from defense and aerospace companies. Labels describe what the posting text says; some
companies ask about work authorization only in the application form.

## AI assistance

Anthropic's Claude was used to brainstorm the project, write and debug the code, label the training data under the
written definition above, and draft the report. All test-set labels were assigned by the author.
