"""
SponsorCheck - build the candidate pool for the hand-labeled TEST set.

Test postings come straight from the career boards of a fixed list of companies chosen for
variety (defense/aerospace, semiconductors, software, AI, finance, healthcare). collect.py is then
run with --exclude data/test_pool.csv, so none of these companies appear in training.

For each company it takes up to PER_COMPANY US postings, preferring internship / new-grad /
early-career titles, and saves the full posting text. You then label every row yourself by
reading the full text:  python label.py --test

Usage
  python collect_test.py
"""

import json
import random
import re
from pathlib import Path

import pandas as pd
import requests

from collect import HEADERS, LISTINGS, STATE_NAMES, STATES, fetch_text, get_json, norm_company, parse_url

SEED = 7
PER_COMPANY = 5
OUT = Path("data/test_pool.csv")

TEST_COMPANIES = [
    # defense / aerospace / national lab (many postings restrict to US persons or citizens)
    "Anduril", "Shield AI", "Astranis", "Lawrence Livermore National Laboratory (LLNL)", "Saronic",
    "Castelion", "True Anomaly", "Hadrian", "Varda Space", "Mach Industries", "Hermeus", "K2 Space",
    "Rocket Lab Corporation", "CHAOS Industries", "STR", "Starfish Space",
    # semiconductors / hardware
    "Lightmatter", "Etched", "Tenstorrent", "Cerebras", "Astera Labs", "SiTime",
    # software / consumer
    "Verkada", "DoorDash", "Figma", "Notion", "Ramp", "Duolingo", "Cloudflare", "Smartsheet", "WhatNot",
    # AI / autonomy / science
    "Perplexity AI", "Lila Sciences", "Zoox", "Physical Intelligence", "Commonwealth Fusion Systems",
    # finance / quant
    "Jane Street", "Robinhood", "Akuna Capital", "DRW", "Fannie Mae", "Self Financial", "Arcesium",
    # healthcare / consulting / retail
    "Benchling", "Solace Health", "The Brattle Group", "Fanatics",
]

EARLY = re.compile(r"intern|co-?op|new grad|new college|graduate|university|campus|early career|"
                   r"entry[- ]level|junior|student|apprentice", re.IGNORECASE)
NON_US = re.compile(r"canada|united kingdom|\buk\b|london|india|germany|ireland|netherlands|singapore|"
                    r"japan|australia|france|poland|israel|mexico|brazil|china|taiwan|korea|spain|"
                    r"toronto|vancouver|bangalore|bengaluru|hyderabad|tokyo|sydney|dublin|amsterdam",
                    re.IGNORECASE)


def us_location(loc):
    s = str(loc or "")
    if not s or NON_US.search(s):
        return False
    low = s.lower()
    if re.search(r"united states|\busa\b|\bu\.s\.|\bus\b|remote", low):
        return True
    if any(name in low for name in STATE_NAMES):
        return True
    return any(code in STATES for code in re.findall(r"\b([A-Z]{2})\b", s))


def board_jobs(ats, board):
    """List (job_id, title, location, url) for every posting on a company's board."""
    out = []
    if ats == "greenhouse":
        d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", f"gh-list/{board}") or {}
        for j in d.get("jobs", []):
            out.append((str(j["id"]), j.get("title", ""), (j.get("location") or {}).get("name", ""), j.get("absolute_url", "")))
    elif ats == "lever":
        d = get_json(f"https://api.lever.co/v0/postings/{board}?mode=json", f"lever-list/{board}") or []
        for j in d:
            out.append((j["id"], j.get("text", ""), (j.get("categories") or {}).get("location", ""), j.get("hostedUrl", "")))
    elif ats == "ashby":
        d = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{board}", f"ashby/{board}") or {}
        for j in d.get("jobs", []):
            if j.get("isListed", True):
                out.append((j["id"], j.get("title", ""), j.get("location", ""), j.get("jobUrl", "")))
    elif ats == "smartrecruiters":
        for offset in range(0, 500, 100):
            d = get_json(f"https://api.smartrecruiters.com/v1/companies/{board}/postings?limit=100&offset={offset}",
                         f"sr-list/{board}/{offset}") or {}
            for j in d.get("content", []):
                loc = j.get("location") or {}
                where = ", ".join(x for x in (loc.get("city"), loc.get("region"), "United States" if loc.get("country") == "us" else loc.get("country")) if x)
                out.append((j["id"], j.get("name", ""), where, f"https://jobs.smartrecruiters.com/{board}/{j['id']}"))
            if len(d.get("content", [])) < 100:
                break
    return out


def main():
    random.seed(SEED)
    listings = []
    for url in LISTINGS.values():
        listings += requests.get(url, headers=HEADERS, timeout=60).json()

    # find each company's job board from the listings
    boards = {}
    for x in listings:
        p = parse_url(x.get("url", ""))
        if p and x.get("company_name") in TEST_COMPANIES:
            boards.setdefault(x["company_name"], {}).setdefault((p[0], p[1]), 0)
            boards[x["company_name"]][(p[0], p[1])] += 1

    rows = []
    for company in TEST_COMPANIES:
        if company not in boards:
            print(f"  {company}: no public board found, skipped")
            continue
        ats, board = max(boards[company], key=boards[company].get)
        jobs = [j for j in board_jobs(ats, board) if us_location(j[2])]
        random.shuffle(jobs)
        jobs.sort(key=lambda j: 0 if EARLY.search(j[1]) else 1)  # early-career first, random within
        taken, titles = 0, set()
        for job_id, title, loc, url in jobs:
            key = re.sub(r"\W+", " ", title.lower()).strip()
            if key in titles:
                continue
            text = fetch_text(ats, board, job_id)
            if len(text) < 300:
                continue
            titles.add(key)
            rows.append({"company": company, "board": board, "ats": ats, "title": title, "location": loc,
                         "url": url, "label": "", "hard_case": "", "label2": "", "notes": "", "text": text})
            taken += 1
            if taken >= PER_COMPANY:
                break
        print(f"  {company:45s} {ats:15s} {taken} postings")

    df = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)  # shuffle companies
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"\nSaved {len(df)} candidate test postings from {df['company'].nunique()} companies to {OUT}")
    print("Next: python collect.py --exclude data/test_pool.csv   then   python label.py --test")


if __name__ == "__main__":
    main()
