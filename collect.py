"""
SponsorCheck - Step 1: build the training pool.

What it does
1. Downloads the SimplifyJobs Summer 2027 internship + new-grad listings (structured JSON).
2. Keeps active, US-based postings hosted on job boards with public APIs
   (Greenhouse, Lever, Ashby, SmartRecruiters).
3. Fetches each posting's full text and strips the HTML.
4. Pulls out every sentence that talks about sponsorship / citizenship / work authorization
   into a short "snippet" so you can label by reading 1-3 sentences instead of the whole posting.
   Postings with no such sentence are pre-labeled 0.
5. Writes data/train_pool.csv

Usage
  pip install requests pandas beautifulsoup4
  python collect.py --max 30                              # quick test run first
  python collect.py --exclude data/test_set.csv           # full run, drops your test-set companies

Raw API responses are cached in data/cache/, so re-running resumes where it stopped.
"""

import argparse
import hashlib
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

LISTINGS = {
    "intern": "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json",
    "newgrad": "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json",
}

DATA = Path("data")
CACHE = DATA / "cache"
HEADERS = {"User-Agent": "Mozilla/5.0 (course project; job-posting text classification)"}

# ---------------------------------------------------------------- US filter
STATES = set(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ "
    "NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split()
)
STATE_NAMES = {
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware",
    "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky",
    "louisiana", "maine", "maryland", "massachusetts", "michigan", "minnesota", "mississippi",
    "missouri", "montana", "nebraska", "nevada", "new hampshire", "new jersey", "new mexico",
    "new york", "north carolina", "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania",
    "rhode island", "south carolina", "south dakota", "tennessee", "texas", "utah", "vermont",
    "virginia", "washington", "west virginia", "wisconsin", "wyoming",
}
US_ALIASES = {"nyc", "sf", "la", "remote in usa", "united states", "usa", "us", "remote"}


def is_us(locations):
    for loc in locations or []:
        s = loc.strip()
        if s.lower() in US_ALIASES or s.lower() in STATE_NAMES:
            return True
        m = re.search(r",\s*([A-Z]{2})$", s)
        if m and m.group(1) in STATES:
            return True
    return False


# ---------------------------------------------------------------- URL -> API
def parse_url(url):
    """Return (ats, board, job_id) or None if the host is unsupported."""
    u = urlparse(url)
    host = u.netloc.lower()
    parts = [p for p in u.path.split("/") if p]
    q = parse_qs(u.query)

    if host in ("job-boards.greenhouse.io", "boards.greenhouse.io"):
        if len(parts) >= 3 and parts[1] == "jobs":
            return ("greenhouse", parts[0], parts[2])
        if parts[:1] == ["embed"] and "for" in q and "token" in q:
            return ("greenhouse", q["for"][0], q["token"][0])
        return None
    if host == "jobs.lever.co" and len(parts) >= 2:
        return ("lever", parts[0], parts[1])
    if host == "jobs.ashbyhq.com" and len(parts) >= 2:
        return ("ashby", parts[0], parts[1])
    if host == "jobs.smartrecruiters.com" and len(parts) >= 2:
        return ("smartrecruiters", parts[0], parts[1].split("-")[0])
    return None


def get_json(url, cache_key):
    """GET with on-disk cache. Returns parsed JSON or None (404, closed posting, error)."""
    path = CACHE / f"{hashlib.md5(cache_key.encode()).hexdigest()}.json"
    if path.exists():
        data = json.loads(path.read_text())
        return data.get("_payload")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload, final = None, False
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                payload, final = r.json(), True
                break
            if r.status_code in (404, 410):
                final = True
                break
            time.sleep(2 * (attempt + 1))
        except (requests.RequestException, ValueError):
            time.sleep(2 * (attempt + 1))
    if final:  # don't cache network errors, so a re-run retries them
        path.write_text(json.dumps({"_payload": payload}))
    time.sleep(0.2)  # be polite
    return payload


def html_to_text(raw):
    if not raw:
        return ""
    soup = BeautifulSoup(html.unescape(raw), "html.parser")
    text = soup.get_text("\n")
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def fetch_text(ats, board, job_id):
    if ats == "greenhouse":
        d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job_id}", f"gh/{board}/{job_id}")
        return html_to_text(d.get("content")) if d else ""

    if ats == "lever":
        d = get_json(f"https://api.lever.co/v0/postings/{board}/{job_id}", f"lever/{board}/{job_id}")
        if not d:
            return ""
        chunks = [d.get("descriptionPlain") or html_to_text(d.get("description"))]
        for lst in d.get("lists", []):
            chunks.append(lst.get("text", ""))
            chunks.append(html_to_text(lst.get("content")))
        chunks.append(d.get("additionalPlain") or html_to_text(d.get("additional")))
        return "\n".join(c for c in chunks if c).strip()

    if ats == "ashby":
        # Ashby's public API returns a whole board at once; it is cached, so one call per company.
        d = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{board}", f"ashby/{board}")
        for job in (d or {}).get("jobs", []):
            if job.get("id") == job_id:
                return job.get("descriptionPlain") or html_to_text(job.get("descriptionHtml"))
        return ""

    if ats == "smartrecruiters":
        d = get_json(f"https://api.smartrecruiters.com/v1/companies/{board}/postings/{job_id}", f"sr/{board}/{job_id}")
        if not d:
            return ""
        sections = (d.get("jobAd") or {}).get("sections") or {}
        return "\n".join(html_to_text((sections.get(k) or {}).get("text")) for k in
                         ("companyDescription", "jobDescription", "qualifications", "additionalInformation")).strip()
    return ""


# ---------------------------------------------------------------- labeling helper
KEYWORDS = re.compile(
    r"sponsor|visa|h-?1b|citizen|green card|permanent resident|u\.\s?s\.\s?person|us person|"
    r"export[- ]control|\bitar\b|clearance|work authori[sz]ation|authori[sz]ed to work|"
    r"legally (?:authorized|eligible)|eligib\w* to work|right to work|immigration|\bcpt\b|\bopt\b",
    re.IGNORECASE,
)


def extract_snippet(text, max_sents=6, max_len=300):
    # protect abbreviations so "U.S. without sponsorship" stays one sentence
    text = re.sub(r"\bU\.\s?S\.(?:\s?A\.)?", "US", text)
    text = re.sub(r"\b(e\.g|i\.e|etc)\.", r"\1", text, flags=re.IGNORECASE)
    sents = re.split(r"(?<=[.!?])\s+|\n+", text)
    hits = [s.strip()[:max_len] for s in sents if KEYWORDS.search(s)]
    seen, out = set(), []
    for s in hits:
        if s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return " || ".join(out[:max_sents])


def model_input(title, text, tail_words=120):
    """What every model reads (TA feedback): the job title plus the sentences that mention
    sponsorship / citizenship / work authorization. If a posting has no such sentence,
    fall back to the last words of the posting, where this statement usually sits."""
    snip = extract_snippet(str(text), max_sents=10, max_len=400)
    body = snip if snip else " ".join(str(text).split()[-tail_words:])
    return f"{title} || {body}"


def norm_company(name):
    s = re.sub(r"[^a-z0-9 ]", " ", str(name).lower())
    s = re.sub(r"\b(inc|llc|corp|corporation|ltd|co|company|technologies|group)\b", " ", s)
    return re.sub(r"\s+", "", s)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=0, help="stop after this many postings with text (0 = no limit)")
    ap.add_argument("--exclude", default="", help="CSV with a 'company' column (your test set) to keep out of training")
    ap.add_argument("--out", default=str(DATA / "train_pool.csv"))
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)

    excluded, excluded_boards = set(), set()
    if args.exclude and Path(args.exclude).exists():
        ex = pd.read_csv(args.exclude)
        excluded = {norm_company(c) for c in ex["company"].dropna()}
        if "board" in ex:
            excluded_boards = {str(b).lower() for b in ex["board"].dropna()}
        print(f"Excluding {len(excluded)} test-set companies")

    rows, seen_text = [], set()
    for repo, url in LISTINGS.items():
        listings = requests.get(url, headers=HEADERS, timeout=60).json()
        cands = [x for x in listings
                 if x.get("active") and x.get("is_visible", True) and is_us(x.get("locations"))
                 and norm_company(x.get("company_name", "")) not in excluded]
        print(f"[{repo}] {len(listings)} listings -> {len(cands)} active, US, not excluded")

        for i, x in enumerate(cands):
            parsed = parse_url(x.get("url", ""))
            if not parsed or parsed[1].lower() in excluded_boards:
                continue
            text = fetch_text(*parsed)
            if len(text) < 300:  # closed posting or fetch failed
                continue
            h = hashlib.md5(text.encode()).hexdigest()
            if h in seen_text:  # same posting listed under several locations
                continue
            seen_text.add(h)
            snippet = extract_snippet(text)
            rows.append({
                "id": x.get("id"),
                "company": x.get("company_name"),
                "title": x.get("title"),
                "locations": "; ".join(x.get("locations") or []),
                "url": x.get("url"),
                "ats": parsed[0],
                "repo": repo,
                "snippet": snippet,
                "label": "" if snippet else 0,
                "text": text,
            })
            if len(rows) % 50 == 0:
                print(f"  {len(rows)} postings collected")
            if args.max and len(rows) >= args.max:
                break
        if args.max and len(rows) >= args.max:
            break

    df = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    need = (df["label"] == "").sum() if len(df) else 0
    print(f"\nSaved {len(df)} postings to {args.out}")
    print(f"{need} have a snippet and need a label; {len(df) - need} were pre-labeled 0 (no mention).")
    if len(df):
        print("Postings per ATS:", df["ats"].value_counts().to_dict())


if __name__ == "__main__":
    main()
