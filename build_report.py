"""Fill the CS 441 final-report template with the SponsorCheck write-up.

Usage: python build_report.py <template.docx> <out.docx>
Numbers come from results/final_metrics.csv, results/distilbert_search.csv and the breakdowns in experiments.py.
"""
import sys

import docx
import pandas as pd
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

src, dst = sys.argv[1], sys.argv[2]
d = docx.Document(src)
T = d.tables
res = pd.read_csv("results/final_metrics.csv")
ds = pd.read_csv("results/distilbert_search.csv")


def m(model, split, col):
    return res[(res.model == model) & (res.split == split)][col].iloc[0]


# ---------------------------------------------------------------- helpers
def runs(par, text, size=None):
    """Add text with **bold** and [[TODO ...]] (yellow highlight) markup."""
    import re
    for tok in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\])", text):
        if not tok:
            continue
        if tok.startswith("**"):
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("[["):
            r = par.add_run(tok[2:-2]); r.bold = True
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        else:
            r = par.add_run(tok)
        if size:
            r.font.size = Pt(size)
    return par


def space(par, after=4):
    pf = par.paragraph_format
    pf.space_after = Pt(after)
    pf.space_before = Pt(0)


def fill(ti, blocks):
    """blocks: list of ('p', text) | ('b', text) bullet | ('img', path, width_in, caption) | ('tbl', df, widths, caption)"""
    cell = T[ti].rows[0].cells[0]
    first = cell.paragraphs[0]
    used_first = False

    def newpar():
        nonlocal used_first
        if not used_first:
            used_first = True
            return first
        return cell.add_paragraph()

    for b in blocks:
        kind = b[0]
        if kind == "p":
            p = newpar(); runs(p, b[1]); space(p, 5)
        elif kind == "b":
            p = newpar(); runs(p, "•  " + b[1]); space(p, 2)
            p.paragraph_format.left_indent = Inches(0.2)
            p.paragraph_format.first_line_indent = Inches(-0.15)
        elif kind == "img":
            p = newpar(); p.add_run().add_picture(b[1], width=Inches(b[2])); space(p, 0)
            c = cell.add_paragraph(); runs(c, b[3], size=9); space(c, 8)
            c.runs[0].italic = True
        elif kind == "tbl":
            df, widths, caption = b[1], b[2], b[3]
            cap = newpar(); runs(cap, caption, size=9); space(cap, 2)
            cap.runs[0].italic = True
            t = cell.add_table(rows=len(df) + 1, cols=len(df.columns))
            borders(t)
            t.autofit = False
            for j, wd in enumerate(widths):
                t.columns[j].width = Inches(wd)
            tblPr = t._tbl.tblPr
            tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), str(int(sum(widths) * 1440))); tw.set(qn("w:type"), "dxa")
            lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed")
            for old in tblPr.findall(qn("w:tblW")):
                tblPr.remove(old)
            tblPr.append(tw); tblPr.append(lay)
            for j, col in enumerate(df.columns):
                cell_fmt(t.cell(0, j), str(col), widths[j], bold=True, shade=True)
            for i, row in enumerate(df.itertuples(index=False), start=1):
                for j, v in enumerate(row):
                    cell_fmt(t.cell(i, j), v, widths[j])
            sp = cell.add_paragraph(); space(sp, 4)


def borders(t):
    tblPr = t._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "9C9C9C")
        b.append(e)
    tblPr.append(b)


def cell_fmt(c, v, width, bold=False, shade=False):
    c.width = Inches(width)
    txt = v if isinstance(v, str) else ("–" if pd.isna(v) else (f"{v:.3f}" if isinstance(v, float) else str(v)))
    p = c.paragraphs[0]
    r = p.add_run(txt); r.font.size = Pt(8.5); r.bold = bold
    space(p, 0)
    if shade:
        tcPr = c._tc.get_or_add_tcPr()
        s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), "EDEDED")
        tcPr.append(s)


# ---------------------------------------------------------------- group table
g = T[0]
for j, txt in enumerate(["Xin Zhang", "xinz13"]):
    p = g.rows[1].cells[j].paragraphs[0]; p.add_run(txt)

# ---------------------------------------------------------------- problem description
fill(1, [("p",
    "International students looking for U.S. internships have to find, in every long job posting, the one statement "
    "about work authorization, and it is often indirect: \"no visa sponsorship now or in the future\", \"must be a U.S. "
    "person (ITAR)\", or \"ability to obtain a Secret clearance\". Misreading it either wastes an application or makes the "
    "student skip a posting that would accept them. **SponsorCheck** is a text classifier that reads a job posting and "
    "predicts whether it excludes candidates who need visa sponsorship, so that this check does not have to be done by hand.")])

fill(2, [("p",
    "The user is an international (F-1) student during recruiting season (roughly August to November), browsing dozens "
    "of internship and new-grad postings per session on a job board or company career site. SponsorCheck would run as a "
    "filter or browser extension that flags excluded postings and shows the sentence the decision is based on. Because "
    "wrongly hiding an open posting costs the student a real opportunity, precision on the \"excluded\" class matters "
    "more than recall: a missed exclusion only means the student reads the posting as they do today.")])

fill(3, [("p",
    "**Raw input:** the text of one U.S. job posting (title and full description, typically 500–1,500 words) from a "
    "company career board. **Prediction:** a binary label y ∈ {0, 1} with a probability, where y = 1 means the posting "
    "excludes people who need sponsorship (no sponsorship now or in the future; U.S. citizenship, permanent residency or "
    "\"U.S. person\" status required; or a security clearance required) and y = 0 means it does not (sponsorship offered, "
    "CPT/OPT accepted, only generic work authorization, equal-opportunity boilerplate, or no statement). All models read "
    "the same representation: the job title plus every sentence that matches a work-authorization keyword list "
    "(sponsor, visa, citizen, U.S. person, ITAR, export control, clearance, authorized to work, CPT/OPT, …), with the last "
    "120 words as a fallback when no sentence matches.")])

# ---------------------------------------------------------------- ML approach
fill(4, [
    ("p", "**1. Keyword rule (non-ML reference).** Hand-written regular expressions for exclusion phrases (\"not / unable "
          "to … sponsor\", \"without … sponsorship\", \"U.S. citizen\", \"U.S. person\", \"green card / permanent resident\", "
          "\"obtain / hold … clearance\") are applied to each extracted sentence, skipping sentences that look like "
          "equal-opportunity statements (\"discriminate\", \"without regard to\"); the posting is labeled 1 if any sentence "
          "matches. We added it at the TA's suggestion: because the inputs are found by keyword search, a rule may already "
          "be strong, and it is what a student does with Ctrl-F. It has no training and no hyperparameters, and it was "
          "written before the test set was labeled."),
    ("p", "**2. TF-IDF + logistic regression (baseline).** Word 1–2-gram TF-IDF features (sublinear term frequency, "
          "min_df = 2) on the same input, fed to an L2-regularized logistic regression. It is the standard, fast and "
          "interpretable text baseline: its largest weights (\"sponsorship\", \"clearance\", \"us citizen\", \"must be\") can be "
          "read directly. It is trained with cross-entropy on 1,200 postings. We tested C ∈ {0.1, 1, 10}, n-grams "
          "{1, 1–2} and class weighting {balanced, none} on the validation set and selected C = 10, 1–2-grams, balanced."),
    ("p", "**3. Fine-tuned DistilBERT (proposed).** distilbert-base-uncased (6 layers, 66M parameters, a distilled BERT) "
          "with a classification head on the [CLS] token, fine-tuned end to end on the same input (max 256 tokens; the "
          "median input is about 150). We chose it because contextual representations should separate look-alike "
          "sentences that a bag of words cannot (\"we do not discriminate on citizenship status\" vs. \"U.S. citizenship "
          "required\"; \"we do sponsor\" vs. \"we do not sponsor\"), and transfer learning needs little labeled data. "
          "Training: AdamW (weight decay 0.01), batch 16, linear warm-up (10%) and decay, gradient clipping, up to 8 "
          "epochs keeping the epoch with the best validation F1. We searched learning rate {2e-5, 5e-5} × class weighting "
          "{balanced, none} with 3 seeds each; the selected model (lr 5e-5, no weighting) averages the probabilities of "
          "its 3 seeds. We report it at threshold 0.5 and at a validation-chosen threshold that targets precision ≥ 0.95."),
])

fill(5, [
    ("b", "**Sentence-level input representation.** Instead of the full posting (median ≈ 4,600 characters), every model "
          "reads only the title and the work-authorization sentences. This removes most of the irrelevant text, makes the "
          "decision explainable (the sentence can be shown to the user), and keeps DistilBERT inputs under its length "
          "limit. The ablation in Table 1 shows it is the single most important design choice."),
    ("b", "**Large-model-to-small-model labeling.** Training labels were produced by a large language model following a "
          "written guideline, and small, cheap models (TF-IDF, DistilBERT) are trained to imitate it, so the deployed "
          "filter could run locally without calling an LLM for every posting. The small models are then evaluated "
          "against independent human labels, which measures how much of the large model's judgment transfers."),
    ("b", "**Precision-oriented operating point and seed ensembling.** The decision threshold is chosen on validation to "
          "meet the proposal's precision target, and DistilBERT predictions are averaged over three seeds to reduce the "
          "large seed-to-seed variance we observed."),
])

# ---------------------------------------------------------------- data
fill(6, [
    ("p", "**Sources.** (a) The SimplifyJobs \"Summer 2027 Internships\" and \"New Grad Positions\" lists on GitHub, used "
          "only as a list of posting URLs (their own sponsorship tags cover < 1% of postings, so we did not use them as "
          "labels). (b) The full posting text, fetched from the public job-board APIs of Greenhouse, Lever, Ashby and "
          "SmartRecruiters, which companies use to embed their job lists on their own websites."),
    ("p", "**Training and validation data.** Of 7,083 active U.S. listings, about 1,800 are hosted on those four boards; "
          "after removing closed postings, duplicates (the same posting listed under several cities) and every company in "
          "the test set, 1,386 postings from 680 companies remain. 797 postings contain no work-authorization sentence and "
          "were labeled 0 automatically. The other 589 share only 358 distinct statements (companies reuse boilerplate), "
          "and these were labeled with LLM assistance (Claude) following our written guideline, checking the full text for "
          "ambiguous fragments. 300 postings (21.6%) are labeled 1. "
          "These training labels were not re-checked by hand, so they may contain some noise; the test labels, in contrast, "
          "were all assigned by the author. We split by "
          "company (85/15, so no company appears in both): 1,200 training postings (251 excluded) and 186 validation "
          "postings (49 excluded)."),
    ("p", "**Test data (designed by us; not an ML dataset).** We chose 47 companies to cover six sectors with different "
          "kinds of statements: defense, aerospace and a national lab (16), semiconductors (6), software (9), AI and science "
          "(5), finance (7), and health, consulting and retail (4). A script pulled up to five U.S. postings per company "
          "from their own career boards, preferring internship and new-grad titles, giving 208 candidates from 42 "
          "companies. The author labeled 201 of them from the full posting text with a terminal tool that highlights "
          "keywords but shows the whole posting, and flagged 42 as hard cases (indirect or look-alike wording). The test "
          "set has 75 excluded and 126 not-excluded postings, and no company overlaps with training (checked by company "
          "name and board ID). In a consistency review we corrected 5 labels: one misread posting (\"We do sponsor\" "
          "labeled 1) and four postings whose company template had been labeled differently elsewhere; all corrections "
          "are logged. We had planned a second annotator for 50 test postings but could not complete it in time, so "
          "inter-annotator agreement is not reported."),
])

fill(7, [
    ("b", "**Collection pipeline.** Joined a public listing file to four different job-board APIs by parsing each posting "
          "URL (board + job ID), with caching, retries, HTML cleaning and de-duplication. The test set was built "
          "differently, company first: we chose the companies, listed their boards and sampled from them."),
    ("b", "**A written labeling guideline with real edge cases.** We decided how to treat, for example, export-control "
          "clauses that leave a license path open (0) vs. \"only U.S. persons\" (1); nationality-specific rules such as the "
          "EAR country groups or NDAA §3112 (0, because they do not exclude everyone who needs sponsorship); \"authorized to "
          "work on an ongoing basis\" (1); accepting CPT/OPT while not sponsoring H-1B (0); and \"clearance preferred\" (0) "
          "vs. required (1)."),
    ("b", "**Careful test annotation.** All 201 test labels were assigned by hand from full text, hard cases were flagged "
          "so they can be evaluated separately, and template-level inconsistencies were audited and logged."),
    ("b", "**Scaling the training labels.** Grouping postings by identical boilerplate cut 589 postings to 358 statements to "
          "label, and LLM-assisted labeling made a 1,386-posting training set possible within the project time."),
])

# ---------------------------------------------------------------- experiments
main = pd.DataFrame([
    ["Keyword rule", m("Keyword rule", "val", "f1_1"), m("Keyword rule", "test", "precision_1"), m("Keyword rule", "test", "recall_1"), m("Keyword rule", "test", "f1_1"), m("Keyword rule", "test", "avg_precision")],
    ["TF-IDF + LR", m("TF-IDF + LR", "val", "f1_1"), m("TF-IDF + LR", "test", "precision_1"), m("TF-IDF + LR", "test", "recall_1"), m("TF-IDF + LR", "test", "f1_1"), m("TF-IDF + LR", "test", "avg_precision")],
    ["  ablation: TF-IDF + LR on full text", m("TF-IDF + LR (full text)", "val", "f1_1"), m("TF-IDF + LR (full text)", "test", "precision_1"), m("TF-IDF + LR (full text)", "test", "recall_1"), m("TF-IDF + LR (full text)", "test", "f1_1"), m("TF-IDF + LR (full text)", "test", "avg_precision")],
    ["DistilBERT, default settings (v1)", m("DistilBERT v1 (default hyperparameters)", "val", "f1_1"), m("DistilBERT v1 (default hyperparameters)", "test", "precision_1"), m("DistilBERT v1 (default hyperparameters)", "test", "recall_1"), m("DistilBERT v1 (default hyperparameters)", "test", "f1_1"), m("DistilBERT v1 (default hyperparameters)", "test", "avg_precision")],
    ["DistilBERT, tuned (proposed)", m("DistilBERT", "val", "f1_1"), m("DistilBERT", "test", "precision_1"), m("DistilBERT", "test", "recall_1"), m("DistilBERT", "test", "f1_1"), m("DistilBERT", "test", "avg_precision")],
    ["  same, threshold for precision ≥ 0.95", m("DistilBERT, P>=0.95 threshold", "val", "f1_1"), m("DistilBERT, P>=0.95 threshold", "test", "precision_1"), m("DistilBERT, P>=0.95 threshold", "test", "recall_1"), m("DistilBERT, P>=0.95 threshold", "test", "f1_1"), m("DistilBERT, P>=0.95 threshold", "test", "avg_precision")],
], columns=["Model", "Val F1", "Test precision", "Test recall", "Test F1", "Test AP"])

s = ds.groupby(["lr", "weighting"]).agg(mean=("val_f1", "mean"), std=("val_f1", "std"), ep=("best_epoch", lambda x: ", ".join(map(str, x)))).reset_index()
search_tbl = pd.DataFrame({
    "Learning rate": [f"{v:.0e}".replace("e-0", "e-") for v in s["lr"]],
    "Class weighting": s["weighting"],
    "Val F1, mean ± std (3 seeds)": [f"{a:.3f} ± {b:.3f}" for a, b in zip(s["mean"], s["std"])],
    "Best epoch per seed": s["ep"],
})

brk = pd.DataFrame([
    ["Hard cases (n = 42; 4 excluded)", "0.786 (4 FN, 5 FP)", "0.905 (4 FN, 0 FP)", "0.905 (4 FN, 0 FP)"],
    ["Defense / aerospace (n = 73; 64 excluded), F1", "0.955", "0.968", "0.887"],
    ["Other sectors (n = 128; 11 excluded), F1", "0.778", "0.632", "0.636"],
    ["Recall: U.S. person / ITAR / export statements (n = 57)", "1.000", "0.930", "0.789"],
    ["Recall: \"authorized to work on an ongoing basis\" (n = 4)", "0.000", "0.000", "0.000"],
], columns=["Test subset", "Keyword rule", "TF-IDF + LR", "DistilBERT"])

fill(8, [
    ("p", "**Metrics.** The positive class is \"excluded\". We report precision, recall and F1 for that class (F1 is the "
          "main metric; precision matters most for users), average precision (AP) for models that output probabilities, "
          "and results on the 42 hand-flagged hard cases and by sector. All hyperparameters and thresholds were chosen on "
          "the validation set; the test set was used once per final model."),
    ("tbl", main, [2.45, 0.85, 1.05, 0.95, 0.85, 0.85],
     "Table 1. Validation F1 and test results (\"excluded\" class). Validation: 186 postings, 49 excluded; test: 201 postings, 75 excluded."),
    ("tbl", search_tbl, [1.2, 1.3, 2.2, 1.6],
     "Table 2. DistilBERT hyperparameter search on validation. The TF-IDF grid (12 settings) is in the repository; the "
     "selected setting had validation F1 0.893, while the default C = 1 had 0.800."),
    ("img", "figures/fig1_test_scores.png", 5.6, "Figure 1. Test-set precision, recall and F1 for the three final models."),
    ("img", "figures/fig2_pr_curves.png", 4.3, "Figure 2. Precision-recall curves on the test set; the keyword rule has no score, so it is one point."),
    ("tbl", brk, [3.3, 1.45, 1.45, 1.45], "Table 3. Test breakdowns (accuracy on hard cases; F1 or recall elsewhere). FN = false negatives, FP = false positives."),
])

fill(9, [
    ("p", "**The proposed model did not generalize to new companies.** On validation (same source list as training) "
          "DistilBERT is clearly best (F1 0.990 vs. 0.915 and 0.893), but on our hand-built test set of unseen companies "
          "it is the weakest (0.847 vs. 0.933 for the keyword rule and 0.923 for TF-IDF; Table 1, Figure 1). Its "
          "precision is comparable (0.935) but its recall drops to 0.773."),
    ("p", "**Why: a shortcut in the training labels.** Most test exclusions (64 of 75) come from defense and "
          "aerospace companies whose export-control templates are worded differently from training. In the training data, "
          "14 of the 18 postings that mention an \"export license\" are labeled 0: their templates say the company will "
          "apply for a license if needed, or that it \"may\" decline non-U.S. persons, which our guideline labels 0. (The "
          "only five that also say \"U.S. person\" are copies of one company's template.) In the test set the same phrase "
          "is used the other way: Varda's policy is \"to only hire U.S. persons who are permitted to have access to our "
          "technology without an export license\". All 11 test postings that mention an export license are exclusions, and "
          "DistilBERT scored every one of them below 0.5, nine below 0.01 (Varda: 0.001). The most likely explanation is "
          "that it learned the phrase (\"export license → not excluded\") rather than the logic of the sentence; TF-IDF, "
          "which adds up many strongly positive terms (\"us person\", \"citizen\", \"itar\"), was mostly not misled. We did "
          "not test this causally, for example by deleting the phrase and re-scoring."),
    ("p", "**Learning helps against look-alikes, not against unseen phrasings.** On the 42 hard cases, the keyword rule "
          "made 5 false positives (equal-opportunity \"citizenship status\" text, export clauses with a license path), while "
          "both learned models made none. But no model recognized \"authorized to work in the U.S. on an ongoing basis\" (0 "
          "of 4), a phrasing that is rare in training."),
    ("p", "**Input representation mattered more than model choice.** Feeding TF-IDF the full posting instead of the "
          "extracted sentences lowers test F1 from 0.923 to 0.769 and validation F1 from 0.893 to 0.500 (Table 1)."),
    ("p", "**Validation from the same source did not predict test performance.** Rankings flip between validation and "
          "test, and the default TF-IDF setting (validation F1 0.800) happens to score 0.973 on test, above the "
          "validation-selected 0.923. Tuning DistilBERT (v1 → v2) raised validation F1 from 0.822 to 0.990 but test F1 only "
          "from 0.829 to 0.847. A company-disjoint split of one listing source underestimates the shift to new sectors; a "
          "validation set built like the test set (hand-picked companies) would be a better guide. The same shift affects "
          "the precision target: DistilBERT's threshold chosen on validation for precision ≥ 0.95 gives only 0.923 on test, "
          "while TF-IDF at 0.5 happens to reach 0.971 (Figure 2)."),
])

fill(10, [
    ("b", "**Test set designed as a stress test:** company-disjoint from training, stratified across six sectors, with "
          "hand-flagged hard cases, so we could explain failures instead of only reporting one number."),
    ("b", "**Fair comparison:** identical inputs and splits for all models; every hyperparameter and threshold chosen on "
          "validation (12-setting TF-IDF grid; 4-setting DistilBERT search × 3 seeds); test used once per final model."),
    ("b", "**Ablation and variance:** input representation (sentences vs. full text), default vs. tuned DistilBERT, and "
          "seed-to-seed spread (Table 2)."),
    ("b", "**Error analysis traced to data:** we linked DistilBERT's misses to a specific pattern in five training labels, "
          "and broke results down by sector and statement type."),
    ("b", "**Transparency about our own mistakes:** error analysis revealed two bugs in sentence extraction (\"itar\" also "
          "matched \"military\", and \"export control\" missed \"export-controlled\"). We fixed both and re-ran every model; "
          "the label corrections are logged in the repository."),
])

# ---------------------------------------------------------------- links, attribution
fill(11, [("p", "https://youtu.be/nndkG4lMR74  (YouTube, unlisted; 4 min 9 s)")])
fill(12, [("p", "https://github.com/john123lalala/sponsorcheck  (collect.py, collect_test.py, label.py, baseline.py, "
               "experiments.py, distilbert_colab_v2.ipynb)")])
fill(13, [("p", "https://github.com/john123lalala/sponsorcheck/tree/main/data  train_pool.csv (1,386 postings with "
               "labels and label source), test_pool.csv (208 candidates, 201 labeled, hard-case flags), "
               "label_corrections.csv; data card in the README (https://github.com/john123lalala/sponsorcheck#data-card).")])
fill(14, [
    ("b", "SimplifyJobs, Summer2027-Internships and New-Grad-Positions (GitHub): listing URLs."),
    ("b", "Greenhouse, Lever, Ashby and SmartRecruiters public job-board APIs: posting text."),
    ("b", "Sanh et al., \"DistilBERT, a distilled version of BERT\" (2019); Hugging Face Transformers; PyTorch; "
          "scikit-learn; pandas; matplotlib; Google Colab (GPU)."),
    ("b", "AI assistance (allowed by the course): Anthropic's Claude was used to brainstorm the project, write and debug "
          "the code, label the training data under our written guideline, and draft this report. All test-set labels were "
          "assigned by the author."),
])
fill(15, [("p", "Xin Zhang (xinz13): individual project. All data collection, test-set design and labeling, experiments "
               "and writing.")])
fill(16, [("p", "Not applicable (one-person project).")])

d.save(dst)
print("saved", dst)
