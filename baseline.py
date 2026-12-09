"""
SponsorCheck - Step 3: prepare the data and run the two simple models.

Models
  keyword  hand-written rule on the work-authorization sentences (non-ML reference, TA feedback)
  tfidf    TF-IDF (1-2 grams) + logistic regression (the ML baseline)

Every model reads the same input: job title + the sentences that mention sponsorship /
citizenship / work authorization (collect.model_input).  --full-text switches TF-IDF to the
whole posting, as an extra comparison for the report.

Data
  data/train_pool.csv  labeled with label.py; 15% of companies held out for validation
  data/test_pool.csv   your hand-labeled test set (collect_test.py + label.py --test): company, title, text, label,
                       optional hard_case (y/blank) and label2 (second labeler, ~50 rows)

Outputs (in results/)
  metrics.csv             one row per model x split
  test_predictions.csv    every test posting with each model's prediction, for error analysis
Also writes data/prepared_train.csv and data/prepared_test.csv for the DistilBERT notebook.

Usage
  python baseline.py
  python baseline.py --full-text
"""

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, cohen_kappa_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import GroupShuffleSplit

from collect import model_input, norm_company

SEED = 42

# ---------------------------------------------------------------- keyword rule
EXCLUDE = re.compile(
    r"\b(?:not|unable to|cannot|can't|won't|no longer)\b[^.|]{0,40}\bsponsor"   # "do not / unable to ... sponsor"
    r"|without (?:the )?(?:need for |requiring |requiring the )?(?:current or future |now or in the future |future |any )?"
    r"(?:(?:visa|employment|immigration|work|h-?1b) ){0,3}sponsorship"         # "authorized ... without sponsorship"
    r"|\bno (?:(?:visa|immigration|employment|work) ){0,2}sponsorship"
    r"|sponsorship (?:is |will )?(?:not|unavailable)"
    r"|\bus citizen|\bus citizenship|united states citizen"
    r"|\bus persons?\b|green card|permanent resident"
    r"|security clearance|\bclearance (?:is )?required|(?:obtain|maintain|hold|active) (?:an? )?(?:\w+ )?clearance",
    re.IGNORECASE,
)
# sentences that use the same words without excluding anyone (EEO boilerplate)
EEO = re.compile(r"discriminat|regardless of|without regard|protected (?:veteran|class|characteristic|status)"
                 r"|equal (?:employment )?opportunity|\beeo\b", re.IGNORECASE)


def keyword_rule(inp):
    sents = str(inp).split(" || ")[1:]  # drop the title
    return int(any(EXCLUDE.search(s) and not EEO.search(s) for s in sents))


# ---------------------------------------------------------------- helpers
def load(path):
    df = pd.read_csv(path, dtype={"label": "string"})
    df = df[df["label"].isin(["0", "1"])].copy()
    df["y"] = df["label"].astype(int)
    df["input"] = [model_input(t, x) for t, x in zip(df["title"], df["text"])]
    df["group"] = df["company"].map(norm_company)
    return df.reset_index(drop=True)


def scores(y, pred, prob=None):
    p, r, f, _ = precision_recall_fscore_support(y, pred, pos_label=1, average="binary", zero_division=np.nan)
    out = {"n": len(y), "n_excluded": int(np.sum(y)), "accuracy": accuracy_score(y, pred),
           "precision_1": p, "recall_1": r, "f1_1": f}
    out["avg_precision"] = average_precision_score(y, prob) if prob is not None and 0 < np.sum(y) < len(y) else np.nan
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default="data/train_pool.csv")
    ap.add_argument("--test", default="data/test_pool.csv")
    ap.add_argument("--full-text", action="store_true", help="TF-IDF on the whole posting instead of the extracted sentences")
    args = ap.parse_args()
    Path("results").mkdir(exist_ok=True)

    # ---- data
    train = load(args.train)
    test = load(args.test)
    leak = set(train["group"]) & set(test["group"])
    if leak:
        print(f"WARNING: {len(leak)} test companies also appear in training, dropping them from training: {sorted(leak)[:10]}")
        train = train[~train["group"].isin(leak)].reset_index(drop=True)

    tr_idx, va_idx = next(GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED)
                          .split(train, groups=train["group"]))
    train["split"] = "train"
    train.loc[va_idx, "split"] = "val"
    tr, va = train.loc[tr_idx], train.loc[va_idx]
    print(f"train {len(tr)} ({tr.y.sum()} excluded) | val {len(va)} ({va.y.sum()} excluded) | "
          f"test {len(test)} ({test.y.sum()} excluded)")
    if test.y.sum() < 40:
        print("NOTE: fewer than 40 excluded postings in the test set; precision estimates will be noisy.")

    cols = ["company", "title", "input", "y", "split"]
    train[cols].to_csv("data/prepared_train.csv", index=False)
    test.assign(split="test")[cols + [c for c in ("hard_case",) if c in test]].to_csv("data/prepared_test.csv", index=False)

    # ---- second-labeler agreement on the test set
    if "label2" in test and test["label2"].notna().any():
        both = test[test["label2"].astype(str).isin(["0", "1", "0.0", "1.0"])]
        kappa = cohen_kappa_score(both["y"], both["label2"].astype(float).astype(int))
        agree = (both["y"] == both["label2"].astype(float).astype(int)).mean()
        print(f"Labeler agreement on {len(both)} test postings: {agree:.1%} raw, Cohen's kappa = {kappa:.2f}")

    # ---- models
    feat = "text" if args.full_text else "input"
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=50000)
    clf = LogisticRegression(class_weight="balanced", max_iter=2000, C=1.0)
    clf.fit(vec.fit_transform(tr[feat]), tr["y"])
    tfidf_name = "tfidf_lr_fulltext" if args.full_text else "tfidf_lr"

    rows, preds = [], test[["company", "title", "y"] + [c for c in ("hard_case",) if c in test]].copy()
    for split_name, d in (("val", va), ("test", test)):
        kw = np.array([keyword_rule(x) for x in d["input"]])
        prob = clf.predict_proba(vec.transform(d[feat]))[:, 1]
        lr = (prob >= 0.5).astype(int)
        rows.append({"model": "keyword_rule", "split": split_name, **scores(d["y"], kw)})
        rows.append({"model": tfidf_name, "split": split_name, **scores(d["y"], lr, prob)})
        if split_name == "test":
            preds["keyword_rule"], preds[tfidf_name], preds[tfidf_name + "_prob"] = kw, lr, prob.round(3)
            if "hard_case" in d and d["hard_case"].astype(str).str.lower().str.startswith("y").any():
                hard = d["hard_case"].astype(str).str.lower().str.startswith("y").values
                rows.append({"model": "keyword_rule", "split": "test_hard", **scores(d["y"][hard], kw[hard])})
                rows.append({"model": tfidf_name, "split": "test_hard", **scores(d["y"][hard], lr[hard], prob[hard])})

    metrics = pd.DataFrame(rows)
    out = Path("results/metrics.csv")
    if out.exists():  # keep results from other runs (e.g. --full-text, DistilBERT)
        old = pd.read_csv(out)
        metrics = pd.concat([old[~old["model"].isin(metrics["model"].unique())], metrics])
    metrics.to_csv(out, index=False)
    preds["model_input"] = test["input"]
    pred_out = Path("results/test_predictions.csv")
    if pred_out.exists():
        old = pd.read_csv(pred_out)
        for c in old.columns:
            if c not in preds and len(old) == len(preds):
                preds[c] = old[c].values
    preds.to_csv(pred_out, index=False)

    show = metrics[metrics["model"].isin(["keyword_rule", tfidf_name])]
    print("\n" + show.round(3).to_string(index=False))
    dist = Path("results/distilbert_metrics.csv")  # downloaded from the Colab notebook
    if dist.exists():
        allm = pd.concat([metrics, pd.read_csv(dist)])
        print("\nAll models on the test set:")
        print(allm[allm["split"].str.startswith("test")].sort_values(["split", "model"]).round(3).to_string(index=False))
    print("\nMost informative TF-IDF features for 'excluded':")
    names = np.array(vec.get_feature_names_out())
    print("  " + ", ".join(names[np.argsort(clf.coef_[0])[-15:][::-1]]))
    print("\nSaved results/metrics.csv, results/test_predictions.csv, data/prepared_*.csv")


if __name__ == "__main__":
    main()
