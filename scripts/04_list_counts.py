"""Step 3: count how many clean emails match each deal name, term and person in lists/.

Run after the cleaner (and again after any list edit or alias rerun):
    python scripts/04_list_counts.py

Reads  data/clean/emails_clean, lists/deals.txt, lists/terms.txt, lists/people.csv
Writes results/step3_list_counts.csv      one row per list item: hits overall, hits in SPE emails, lift
       results/step3_email_matches.parquet one row per email with at least one match (id + matched items),
                                          for reuse in steps 4-6

Match rules
- Deals: same as 03_clean_emails.py: \\b(name)\\b, case-insensitive, on subject + body,
  using the cleaner's DEFAULT_DEALS plus lists/deals.txt.
- Terms: case-insensitive whole phrase; a space or hyphen in a term matches any run of spaces/hyphens,
  so "mark to market" = "mark-to-market". Word edges use (?<!\\w) / (?!\\w), so "3%" works.
- People: the person's address is the sender_person or in recipient_persons (merged aliases).
"SPE emails" are those naming an LJM/Raptor/Chewco vehicle (CORE below); lift = how many times more
common an item is in SPE emails than in all emails.

Each email's text is read once and checked against every pattern; the emails are split across all CPU
cores. A lowercase substring check skips the regex for emails that cannot match.
"""
import importlib.util
import os
import re
import time
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

ROOT = Path(os.environ.get("ENRON_ROOT", Path(__file__).resolve().parent.parent))
CLEAN = ROOT / "data" / "clean" / "emails_clean"
LISTS = ROOT / "lists"
RES = ROOT / "results"
CORE = re.compile(r"\b(LJM\w*|Raptors?|Chewco|Talon|Timberwolf|Porcupine|Bobcat|Harrier I|Grizzly I"
                  r"|Pronghorn I|Roadrunner I|Swap Sub)\b", re.I)


def cleaner_defaults():
    """Read DEFAULT_DEALS from 03_clean_emails.py so the two scripts never disagree."""
    spec = importlib.util.spec_from_file_location("clean", ROOT / "scripts" / "03_clean_emails.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.DEFAULT_DEALS)


def read_lines(path):
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]


def deal_rx(name):
    return re.compile(r"\b(" + re.escape(name) + r")\b", re.I)


def term_rx(term):
    parts = [re.escape(p) for p in re.split(r"[\s\-]+", term.strip())]
    return re.compile(r"(?<!\w)" + r"[\s\-]+".join(parts) + r"(?!\w)", re.I)


def prefilter(item):
    """Longest lowercase word of the item; an email without it cannot match."""
    return max(re.split(r"[\s\-]+", item.lower()), key=len)


# Set in each worker by init(); patterns travel as (prefilter, regex source) so this works with
# fork, forkserver and spawn (Windows).
PATTERNS = []


def init(specs):
    global PATTERNS
    PATTERNS = [(key, re.compile(src, re.I)) for key, src in specs]


def scan(texts):
    out = []
    for t in texts:
        low = t.lower()
        out.append([k for k, (key, rx) in enumerate(PATTERNS) if key in low and rx.search(t)])
    return out


def main():
    t0 = time.time()
    df = pd.read_parquet(CLEAN, columns=["id", "subject", "body", "sender_person", "recipient_persons"])
    text = (df["subject"].fillna("") + " \n " + df["body"].fillna("")).tolist()
    t_load = time.time() - t0

    deals = sorted(set(cleaner_defaults()) | set(read_lines(LISTS / "deals.txt")), key=str.lower)
    terms = list(dict.fromkeys(read_lines(LISTS / "terms.txt")))
    items = [("deal", d) for d in deals] + [("term", t) for t in terms]
    specs = [(prefilter(x), (deal_rx(x) if kind == "deal" else term_rx(x)).pattern) for kind, x in items]
    specs.append(("", CORE.pattern))                 # last pattern = SPE flag
    core_k = len(specs) - 1

    t1 = time.time()
    n, workers = len(text), os.cpu_count() or 1
    step = -(-n // (workers * 4))
    with Pool(workers, initializer=init, initargs=(specs,)) as pool:
        matches = [h for part in pool.map(scan, [text[i:i + step] for i in range(0, n, step)]) for h in part]
    t_scan = time.time() - t1

    is_spe = [core_k in h for h in matches]
    n_spe = sum(is_spe)
    rows = []
    for k, (kind, name) in enumerate(items):
        hit = [i for i, h in enumerate(matches) if k in h]
        rows.append((kind, name, len(hit), sum(is_spe[i] for i in hit)))

    # People: address match on merged sender/recipients
    people = pd.read_csv(LISTS / "people.csv") if (LISTS / "people.csv").exists() else pd.DataFrame()
    pmatch = [[] for _ in range(n)]
    if len(people):
        # people without an address in the corpus (empty email) get zero counts
        idx = {e.strip().lower(): j for j, e in enumerate(people["email"].fillna("")) if e.strip()}
        for i, (s, r) in enumerate(zip(df["sender_person"], df["recipient_persons"])):
            pmatch[i] = sorted({idx[a] for a in [s, *r] if a in idx})
        for j, (name, email) in enumerate(zip(people["name"], people["email"].fillna(""))):
            hit = [i for i in range(n) if j in pmatch[i]]
            rows.append(("person", f"{name} <{email}>", len(hit), sum(is_spe[i] for i in hit)))

    out = pd.DataFrame(rows, columns=["list", "item", "emails", "spe_emails"])
    out["pct_of_spe"] = (100 * out["spe_emails"] / max(n_spe, 1)).round(1)
    out["lift"] = ((out["spe_emails"] / max(n_spe, 1)) / (out["emails"] / n)).where(out["emails"] > 0, 0).round(1)
    RES.mkdir(exist_ok=True)
    out.to_csv(RES / "step3_list_counts.csv", index=False)

    any_deal = [any(items[k][0] == "deal" for k in h if k != core_k) for h in matches]
    per = pd.DataFrame({
        "id": df["id"],
        "spe_core": is_spe,
        "names_deal": any_deal,
        "deals": [[items[k][1] for k in h if k != core_k and items[k][0] == "deal"] for h in matches],
        "terms": [[items[k][1] for k in h if k != core_k and items[k][0] == "term"] for h in matches],
        "people": [[people["email"].iat[j] for j in p] for p in pmatch],
    })
    keep = per["deals"].str.len().gt(0) | per["terms"].str.len().gt(0) | per["people"].str.len().gt(0)
    per[keep].to_parquet(RES / "step3_email_matches.parquet", index=False)

    print(f"{n:,} emails | {len(deals)} deals, {len(terms)} terms, {len(people)} people | "
          f"{workers} workers")
    print(f"emails naming a deal: {sum(any_deal):,} | SPE core emails: {n_spe:,}")
    print(f"time: load {t_load:.1f}s, scan {t_scan:.1f}s, total {time.time() - t0:.1f}s")
    print("wrote results/step3_list_counts.csv and results/step3_email_matches.parquet")


if __name__ == "__main__":
    main()
