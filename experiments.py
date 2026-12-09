"""
SponsorCheck - Step 5: final experiments, tables and figures for the report.

Reads
  data/prepared_train.csv, data/prepared_test.csv      (written by baseline.py)
  data/train_pool.csv, data/test_pool.csv              (for the full-text ablation)
  results/distilbert_metrics.csv, distilbert_search.csv, distilbert_test_predictions.csv   (Colab v2)
  results/v1_default/distilbert_metrics.csv            (Colab v1, default hyperparameters)

Does
  1. keyword rule (no hyperparameters)
  2. TF-IDF + logistic regression: grid search on the VALIDATION set, best setting evaluated on test once
  3. ablation: the same TF-IDF model on the full posting text instead of the extracted sentences
  4. merges DistilBERT results; breakdowns on hard cases, sector, and type of statement
  5. figures/ fig1_test_scores.png, fig2_pr_curves.png ; results/report_tables.md

Usage
  python experiments.py
"""

import itertools
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import GroupShuffleSplit

from baseline import SEED, keyword_rule, load, scores

R, F = Path("results"), Path("figures")
F.mkdir(exist_ok=True)
COLORS = {"Keyword rule": "#257de0", "TF-IDF + LR": "#f47230", "DistilBERT": "#00b894"}
DEFENSE = {"Anduril", "Shield AI", "Astranis", "Lawrence Livermore National Laboratory (LLNL)", "Saronic", "Castelion",
           "True Anomaly", "Hadrian", "Varda Space", "Hermeus", "K2 Space", "Rocket Lab Corporation", "CHAOS Industries",
           "STR", "Starfish Space"}


def fmt(x):
    return "–" if pd.isna(x) else f"{x:.3f}"


def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(lines)


def main():
    # same data and company-level split as baseline.py (and therefore as the Colab notebook)
    train = load("data/train_pool.csv")
    test = load("data/test_pool.csv")
    train = train[~train["group"].isin(set(test["group"]))].reset_index(drop=True)
    i_tr, i_va = next(GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED).split(train, groups=train["group"]))
    tr, va = train.loc[i_tr], train.loc[i_va]
    prep = pd.read_csv("data/prepared_train.csv")
    assert (prep.loc[prep.split == "val", "title"].values == va["title"].values).all(), "split differs from baseline.py"
    hard = test["hard_case"].astype(str).str.lower().str.startswith("y").values
    out = []

    # ---- 1. keyword rule
    kw = {n: np.array([keyword_rule(x) for x in d["input"]]) for n, d in (("val", va), ("test", test))}

    # ---- 2. TF-IDF + LR, grid search on validation
    grid = list(itertools.product([0.1, 1.0, 10.0], [(1, 1), (1, 2)], ["balanced", None]))
    search = []
    for C, ngr, cw in grid:
        vec = TfidfVectorizer(ngram_range=ngr, min_df=2, sublinear_tf=True, max_features=50000)
        clf = LogisticRegression(C=C, class_weight=cw, max_iter=3000)
        clf.fit(vec.fit_transform(tr["input"]), tr["y"])
        p = clf.predict_proba(vec.transform(va["input"]))[:, 1]
        search.append({"C": C, "ngrams": f"{ngr[0]}-{ngr[1]}", "class_weight": cw or "none",
                       "val_f1": scores(va["y"], (p >= .5).astype(int))["f1_1"]})
    search = pd.DataFrame(search).sort_values("val_f1", ascending=False).reset_index(drop=True)
    best = search.iloc[0]
    ngr = tuple(int(x) for x in best["ngrams"].split("-"))
    cw = None if best["class_weight"] == "none" else "balanced"

    def tfidf_fit(Xtr, ytr):
        vec = TfidfVectorizer(ngram_range=ngr, min_df=2, sublinear_tf=True, max_features=50000)
        clf = LogisticRegression(C=best["C"], class_weight=cw, max_iter=3000).fit(vec.fit_transform(Xtr), ytr)
        return lambda X: clf.predict_proba(vec.transform(X))[:, 1]

    tf = tfidf_fit(tr["input"], tr["y"])
    p_tf = {"val": tf(va["input"]), "test": tf(test["input"])}

    # ---- 3. ablation: full posting text
    tf_full = tfidf_fit(tr["text"], tr["y"])
    p_full = {"val": tf_full(va["text"]), "test": tf_full(test["text"])}

    # ---- 4. DistilBERT (Colab)
    dm = pd.read_csv(R / "distilbert_metrics.csv")
    dp = pd.read_csv(R / "distilbert_test_predictions.csv")
    assert (dp["company"].values == test["company"].values).all() and (dp["y"].values == test["y"].values).all()
    p_bert_test = dp["distilbert_prob"].values
    v1 = pd.read_csv(R / "v1_default" / "distilbert_metrics.csv")
    ds = pd.read_csv(R / "distilbert_search.csv")

    rows = []
    for split, d in (("val", va), ("test", test)):
        rows.append({"model": "Keyword rule", "split": split, **scores(d["y"].values, kw[split])})
        rows.append({"model": "TF-IDF + LR", "split": split, **scores(d["y"].values, (p_tf[split] >= .5).astype(int), p_tf[split])})
        rows.append({"model": "TF-IDF + LR (full text)", "split": split,
                     **scores(d["y"].values, (p_full[split] >= .5).astype(int), p_full[split])})
        for name, lab in (("DistilBERT", "distilbert"), ("DistilBERT, P>=0.95 threshold", "distilbert_tuned")):
            m = dm[(dm.model == lab) & (dm.split == split)].iloc[0]
            rows.append({"model": name, "split": split, **m.drop(["model", "split"]).to_dict()})
        m = v1[(v1.model == "distilbert") & (v1.split == split)].iloc[0]
        rows.append({"model": "DistilBERT v1 (default hyperparameters)", "split": split, **m.drop(["model", "split"]).to_dict()})
    res = pd.DataFrame(rows)
    res.to_csv(R / "final_metrics.csv", index=False)

    preds = {"Keyword rule": kw["test"], "TF-IDF + LR": (p_tf["test"] >= .5).astype(int),
             "DistilBERT": (p_bert_test >= .5).astype(int)}
    y = test["y"].values

    # breakdowns on the test set
    def f1(mask, pred):
        return scores(y[mask], pred[mask])
    sector = np.where(test["company"].isin(DEFENSE), "defense/aerospace", "other")
    cats = [("US person / ITAR / export control", r"us person|\bitar\b|export"), ("citizenship / green card", r"citizen|permanent resident|green card"),
            ("security clearance", r"clearance"), ("no sponsorship", r"sponsor"), ("'ongoing / permanent basis'", r"ongoing basis|permanent basis|indefinite")]
    def cat(s):
        s = s.lower()
        return next((n for n, pat in cats if re.search(pat, s)), "other")
    stmt = test["input"].map(cat).values

    brk = []
    for name, pred in preds.items():
        brk.append({"model": name, "subset": "all test (n=201)", **{k: v for k, v in scores(y, pred).items() if k in ("accuracy", "precision_1", "recall_1", "f1_1")}})
        brk.append({"model": name, "subset": f"hard cases (n={hard.sum()})", **{k: v for k, v in f1(hard, pred).items() if k in ("accuracy", "precision_1", "recall_1", "f1_1")}})
        for s in ("defense/aerospace", "other"):
            m = sector == s
            brk.append({"model": name, "subset": f"{s} (n={m.sum()})", **{k: v for k, v in f1(m, pred).items() if k in ("accuracy", "precision_1", "recall_1", "f1_1")}})
    brk = pd.DataFrame(brk)

    rec = []
    for c in [n for n, _ in cats]:
        m = (stmt == c) & (y == 1)
        if m.sum():
            rec.append({"statement type (excluded postings)": c, "n": int(m.sum()), **{k: float(v[m].mean()) for k, v in preds.items()}})
    rec = pd.DataFrame(rec)

    # ---- tables
    show = res.copy()
    show = show[["model", "split", "n", "n_excluded", "accuracy", "precision_1", "recall_1", "f1_1", "avg_precision"]]
    ds_sum = ds.groupby(["lr", "weighting"]).agg(val_f1_mean=("val_f1", "mean"), val_f1_std=("val_f1", "std"),
                                                  best_epochs=("best_epoch", lambda s: ", ".join(map(str, s)))).reset_index()
    with open(R / "report_tables.md", "w") as fh:
        fh.write("## Main results\n\n" + md_table(show) + "\n\n")
        fh.write("## TF-IDF grid (validation F1)\n\n" + md_table(search) + "\n\n")
        fh.write("## DistilBERT search (validation F1 over 3 seeds)\n\n" + md_table(ds_sum) + "\n\n")
        fh.write("## Test breakdowns\n\n" + md_table(brk) + "\n\n")
        fh.write("## Recall by statement type\n\n" + md_table(rec) + "\n")
    print(open(R / "report_tables.md").read())

    # ---- figure 1: test precision / recall / F1 per model
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#9c9c9c",
                         "axes.labelcolor": "#333333", "xtick.color": "#555555", "ytick.color": "#555555"})
    metrics = [("precision_1", "Precision"), ("recall_1", "Recall"), ("f1_1", "F1")]
    fig, ax = plt.subplots(figsize=(6.0, 2.9), dpi=200)
    names = list(COLORS)
    w = 0.26
    for i, name in enumerate(names):
        r = res[(res.model == name) & (res.split == "test")].iloc[0]
        vals = [r[m] for m, _ in metrics]
        xs = np.arange(len(metrics)) + (i - 1) * (w + 0.02)
        bars = ax.bar(xs, vals, width=w, color=COLORS[name], label=name, edgecolor="white", linewidth=1.0)
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.012, f"{v:.2f}", ha="center", va="bottom", fontsize=7.5, color="#333333")
    ax.set_xticks(np.arange(len(metrics)), [l for _, l in metrics])
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("score on test set ('excluded' class)")
    ax.set_title("Test-set precision, recall and F1 by model (n = 201, 75 excluded)", fontsize=9.5, color="#222222", loc="left")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    fig.savefig(F / "fig1_test_scores.png", bbox_inches="tight")
    plt.close(fig)

    # ---- figure 2: precision-recall curves on the test set
    fig, ax = plt.subplots(figsize=(4.6, 3.2), dpi=200)
    for name, p in (("TF-IDF + LR", p_tf["test"]), ("DistilBERT", p_bert_test)):
        pr, rc, _ = precision_recall_curve(y, p)
        ap = res[(res.model == name) & (res.split == "test")]["avg_precision"].iloc[0]
        ax.step(rc, pr, where="post", color=COLORS[name], linewidth=2, label=f"{name} (AP {ap:.2f})")
    k = res[(res.model == "Keyword rule") & (res.split == "test")].iloc[0]
    ax.scatter([k.recall_1], [k.precision_1], s=60, color=COLORS["Keyword rule"], edgecolor="white", linewidth=1.5,
               zorder=5, label="Keyword rule (single point)")
    ax.axhline(0.95, color="#9c9c9c", linewidth=0.8, linestyle="--")
    ax.text(0.02, 0.952, "precision target 0.95", fontsize=7, color="#666666", va="bottom")
    ax.set_xlabel("recall ('excluded')")
    ax.set_ylabel("precision ('excluded')")
    ax.set_xlim(0, 1.02); ax.set_ylim(0.3, 1.02)
    ax.set_title("Precision-recall on the test set", fontsize=9.5, color="#222222", loc="left")
    ax.grid(color="#eeeeee", linewidth=0.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(F / "fig2_pr_curves.png", bbox_inches="tight")
    plt.close(fig)
    print("figures saved")


if __name__ == "__main__":
    main()
