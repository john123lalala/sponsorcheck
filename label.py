"""
SponsorCheck - label postings in the terminal. Progress is saved after every key, so you can
quit (q) and resume any time.

  python label.py --test       label the TEST set from the full posting text   (you)
  python label.py --second     second labeler: first 50 test rows -> label2    (a friend)
  python label.py              label TRAINING snippets (only if not already labeled)

Labeling rule
  1  excludes people who need sponsorship: "no sponsorship", "without sponsorship now or in the
     future", US citizen / green card / "U.S. person" (ITAR, export control) / security clearance
  0  does not exclude: offers sponsorship, accepts CPT/OPT, only says "authorized to work in the US",
     EEO "citizenship status" boilerplate, or says nothing

Keys (test / second mode)
  1 / 0     label
  1h / 0h   label AND mark as a hard case (tricky or indirect wording)
  x         drop this posting (not a real US job, broken text, duplicate)
  u         undo last      q   save and quit
"""

import argparse
import re
import shutil
import textwrap

import pandas as pd

from collect import KEYWORDS

HL, RESET, DIM = "\033[1;33m", "\033[0m", "\033[2m"


def highlight(s):
    return KEYWORDS.sub(lambda m: f"{HL}{m.group(0)}{RESET}", s)


def show_full(text, width):
    """Print the whole posting; sentences that mention work authorization are bright, the rest dim."""
    for para in re.split(r"\n+", str(text)):
        para = para.strip()
        if not para:
            continue
        hit = bool(KEYWORDS.search(para))
        body = textwrap.fill(para, width)
        print(highlight(body) if hit else f"{DIM}{body}{RESET}")


def label_test(path, col, limit):
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    shutil.copy(path, path + ".bak")
    rows = [i for i in df.index[:limit] if df.at[i, col] == "" and df.at[i, "label"] != "drop"]
    width = min(shutil.get_terminal_size().columns, 110)
    history, pos = [], 0
    while pos < len(rows):
        i = rows[pos]
        r = df.loc[i]
        print("\n" * 2 + "#" * width)
        show_full(r["text"], width)
        print("-" * width)
        done = (df[col].isin(["0", "1"])).sum()
        ones = (df[col] == "1").sum()
        print(f"{r['company']} | {r['title']} | {r['location']}")
        print(f"[{done} labeled, {ones} excluded so far]")
        key = input("label [1 / 0 / 1h / 0h / x / u / q]: ").strip().lower()
        if key in ("1", "0", "1h", "0h"):
            df.at[i, col] = key[0]
            if col == "label":
                df.at[i, "hard_case"] = "y" if key.endswith("h") else ""
            history.append(i)
            pos += 1
        elif key == "x" and col == "label":
            df.at[i, "label"] = "drop"
            history.append(i)
            pos += 1
        elif key == "u" and history:
            last = history.pop()
            df.at[last, col] = ""
            if col == "label":
                df.at[last, "hard_case"] = ""
            pos = rows.index(last)
        elif key == "q":
            break
        df.to_csv(path, index=False)
    df.to_csv(path, index=False)
    done = df[col].isin(["0", "1"]).sum()
    print(f"\nSaved. {done} labeled ({(df[col] == '1').sum()} excluded, "
          f"{(df.get('hard_case', '') == 'y').sum() if col == 'label' else '-'} hard cases).")


def label_train(path):
    df = pd.read_csv(path, dtype={"label": "string"})
    df["label"] = df["label"].fillna("")
    shutil.copy(path, path + ".bak")
    todo = [i for i in df.index if df.at[i, "label"] == ""]
    width = min(shutil.get_terminal_size().columns, 110)
    print(f"{len(todo)} postings need a label.")
    history, pos = [], 0
    while pos < len(todo):
        i = todo[pos]
        row = df.loc[i]
        print("\n" + "=" * width)
        print(f"[{pos + 1}/{len(todo)}]  {row['company']} - {row['title']}")
        for sent in str(row["snippet"]).split(" || "):
            print(textwrap.fill(highlight(sent), width, initial_indent="  > ", subsequent_indent="    "))
        key = input("label [1/0/f(ull text)/s(kip)/u/q]: ").strip().lower()
        if key in ("0", "1"):
            df.at[i, "label"] = key
            history.append(i)
            df.to_csv(path, index=False)
            pos += 1
        elif key == "f":
            show_full(row["text"], width)
        elif key == "s":
            pos += 1
        elif key == "u" and history:
            last = history.pop()
            df.at[last, "label"] = ""
            df.to_csv(path, index=False)
            pos = todo.index(last)
        elif key == "q":
            break
    df.to_csv(path, index=False)
    print(f"\nSaved. {(df['label'] != '').sum()}/{len(df)} labeled.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="label data/test_pool.csv from full text")
    ap.add_argument("--second", action="store_true", help="second labeler: first 50 test rows into label2")
    ap.add_argument("--file", default=None)
    args = ap.parse_args()
    if args.test:
        label_test(args.file or "data/test_pool.csv", "label", 10 ** 9)
    elif args.second:
        label_test(args.file or "data/test_pool.csv", "label2", 50)
    else:
        label_train(args.file or "data/train_pool.csv")


if __name__ == "__main__":
    main()
