"""Step 5: keyword ranking (Andrew).

Run after steps 2-3, and again after any edit to lists/ (about 2-3 minutes):
    python scripts/05_keyword_ranking.py

What it does
1. Candidate set: clean emails that name an SPE vehicle or deal (lists/deals.txt plus the cleaner's
   DEFAULT_DEALS, matched exactly as in steps 2-3, so the raw count equals step 3's 737).
   Exception found by reading 20 random hits: "Rhythms" on its own is mostly noise (circadian rhythms,
   @rhythms.net addresses, telecom newsletters, Enron's restricted-stock list). An email that names no
   other deal counts only if it uses "Rhythms" for Enron's Rhythms shares or their hedge
   ("Rhythms stock", "Rhythms sale", "Rhythms hedge", ...). Two more false matches found in step 6 review
   are blanked out before matching: "Raptor Center" (a bird sanctuary) and "Pronghorn I/C" (a pipeline
   interconnect building, not the Raptor company Pronghorn I).
2. Drops after-the-fact emails, which the definition puts out of scope: news digests and forwarded
   articles (subject words like "Enron Mentions", or the body cites a news outlet or a copyright line),
   and the Oct-Nov 2001 document-preservation notices that list every LJM deal by name. Saved to
   results/step5_after_the_fact.csv so reviewers can check them.
3. BM25 ranking of the remaining candidates against lists/terms.txt minus lists/step5_dropped_terms.txt.
   BM25 scores an email higher when it contains search terms that are rare across all 206,607 clean
   emails, several times, without letting long emails win just by being long. Formula and settings match
   Elasticsearch (the course server): k1 = 1.2, b = 0.75, idf = ln(1 + (N - df + 0.5) / (df + 0.5)),
   with N and df counted over all clean emails. Multi-word terms ("credit capacity") count as whole
   phrases, matched with the same rule as scripts/04_list_counts.py ("mark to market" = "mark-to-market").
4. Writes 20 random hits per term from the remaining candidates to results/step5_term_samples.csv for
   the "read 20 hits per word" check. Terms judged mostly noise are listed, with the reason, in
   lists/step5_dropped_terms.txt; they are still counted in the stats file but add nothing to the score.

Reads  data/clean/emails_clean, lists/deals.txt, lists/terms.txt, lists/step5_dropped_terms.txt
Writes results/step5_candidates.parquet    candidates ranked by BM25 (input for step 6)
       results/step5_candidates_top100.csv  readable top 100
       results/step5_after_the_fact.csv     emails dropped as news or legal notices, with the reason
       results/step5_term_stats.csv         per term: hits overall, hits in candidates, idf, kept/dropped
       results/step5_term_samples.csv       up to 20 random candidate hits per term, with a snippet
       results/funnel_step5.csv             counts for the funnel log
"""
import importlib.util
import math
import os
import re
import time
from pathlib import Path

import pandas as pd

ROOT = Path(os.environ.get("ENRON_ROOT", Path(__file__).resolve().parent.parent))
CLEAN = ROOT / "data" / "clean" / "emails_clean"
LISTS = ROOT / "lists"
RES = ROOT / "results"
SEED = 42
K1, B = 1.2, 0.75                      # Elasticsearch defaults
SAMPLES_PER_TERM = 20

# "Rhythms" alone counts only when it means Enron's Rhythms shares or the LJM1 hedge on them.
RHYTHMS_SENSE = re.compile(
    r"(?<![@.\w])Rhythms\s+(?:stock|shares?|position|hedge|sales?|investment|warrants?|restriction)", re.I)

# Known false matches, found in step 6 review: a bird sanctuary and a pipeline interconnect building.
# They are blanked out before deal matching only.
FALSE_MATCH = re.compile(r"Raptor\s+Cent(?:er|re)|Pronghorn\s+I/C", re.I)

# After-the-fact emails (out of scope by the definition).
NEWS_SUBJECT = re.compile(
    r"mentions|news|headlines|reports --|venturewire|\barticles?\b|monitor|playing defense|analyst|"
    r"economist|press release|clips", re.I)
NEWS_BODY = re.compile(
    r"all rights reserved|copyright|\(c\) ?(?:19|20)\d\d|dow jones|associated press|reuters|"
    r"wall street journal|new york times|financial times|houston chronicle|bloomberg|business ?week|"
    r"forbes|fortune magazine|marketwatch|thestreet|motley fool", re.I)
LEGAL_HOLD = re.compile(r"document preservation|important announcement regarding|electronic file request", re.I)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_lines(path):
    if not path.exists():
        return []
    return [l.split("#")[0].strip() for l in path.read_text().splitlines()
            if l.strip() and not l.startswith("#") and l.split("#")[0].strip()]


def after_the_fact(subject, body):
    if LEGAL_HOLD.search(subject):
        return "document-preservation notice"
    if NEWS_SUBJECT.search(subject):
        return "news (subject)"
    if NEWS_BODY.search(body):
        return "news or press (cites an outlet or copyright)"
    return ""


def main():
    t0 = time.time()
    counts = load_module("counts", ROOT / "scripts" / "04_list_counts.py")   # same match rules as step 3
    deals = sorted(set(counts.cleaner_defaults()) | set(read_lines(LISTS / "deals.txt")), key=str.lower)
    all_terms = list(dict.fromkeys(read_lines(LISTS / "terms.txt")))
    dropped = set(read_lines(LISTS / "step5_dropped_terms.txt"))

    df = pd.read_parquet(CLEAN, columns=["id", "date", "sender_person", "recipient_persons",
                                         "n_recipients", "subject", "thread_subject", "body"])
    df = df.reset_index(drop=True)
    n_all = len(df)
    text = (df["subject"].fillna("") + " \n " + df["body"].fillna("")).tolist()
    lows = [t.lower() for t in text]

    # 1. Names a deal
    deal_rx = {d: counts.deal_rx(d) for d in deals}
    dtext = [FALSE_MATCH.sub(" ", t) for t in text]
    n_named = sum(1 for t, low in zip(text, lows) if any(d.lower() in low and rx.search(t)
                                                          for d, rx in deal_rx.items()))
    raw_hits = [[d for d, rx in deal_rx.items() if d.lower() in t.lower() and rx.search(t)] for t in dtext]
    hits = [[] if h == ["Rhythms"] and not RHYTHMS_SENSE.search(t) else h for h, t in zip(raw_hits, text)]
    df["deals"] = hits
    named = [i for i, h in enumerate(hits) if h]

    # 2. Drop after-the-fact emails
    reasons = {i: after_the_fact(df.at[i, "subject"] or "", df.at[i, "body"] or "") for i in named}
    keep = [i for i in named if not reasons[i]]
    gone = df.loc[[i for i in named if reasons[i]], ["id", "date", "sender_person", "subject"]].copy()
    gone["reason"] = [reasons[i] for i in gone.index]

    # 3. BM25 with idf from all clean emails
    term_rx = {t: counts.term_rx(t) for t in all_terms}
    pre = {t: counts.prefilter(t) for t in all_terms}
    dfreq = {t: 0 for t in all_terms}
    for t_, low in zip(text, lows):
        for t, rx in term_rx.items():
            if pre[t] in low and rx.search(t_):
                dfreq[t] += 1
    idf = {t: math.log(1 + (n_all - dfreq[t] + 0.5) / (dfreq[t] + 0.5)) for t in all_terms}
    tok = re.compile(r"\w+")
    avgdl = sum(len(tok.findall(t)) for t in text) / n_all

    scores, matched, tfs = [], [], []
    for i in keep:
        t_, low = text[i], lows[i]
        dl = len(tok.findall(t_))
        s, tf_row = 0.0, {}
        for t, rx in term_rx.items():
            tf = len(rx.findall(t_)) if pre[t] in low else 0
            if not tf:
                continue
            tf_row[t] = tf
            if t not in dropped:
                s += idf[t] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / avgdl))
        scores.append(round(s, 3))
        matched.append([t for t in tf_row if t not in dropped])
        tfs.append(tf_row)
    cand = df.loc[keep].copy()
    cand["bm25"] = scores
    cand["terms"] = matched
    cand["n_terms"] = cand["terms"].str.len()
    cand = cand.sort_values(["bm25", "date"], ascending=[False, True]).reset_index(drop=True)
    cand["rank"] = range(1, len(cand) + 1)

    # 4. Term stats and samples
    rows, samples = [], []
    for t in all_terms:
        idx = [k for k, row in enumerate(tfs) if t in row]
        rows.append((t, dfreq[t], len(idx), round(idf[t], 2), "dropped" if t in dropped else "kept"))
        if not idx:
            continue
        for k in pd.Series(idx).sample(min(SAMPLES_PER_TERM, len(idx)), random_state=SEED):
            i = keep[k]
            m = term_rx[t].search(text[i])
            a = max(0, m.start() - 120)
            samples.append({"term": t, "id": df.at[i, "id"], "date": df.at[i, "date"].date(),
                            "sender": df.at[i, "sender_person"], "subject": df.at[i, "subject"],
                            "deals": ", ".join(df.at[i, "deals"]),
                            "snippet": re.sub(r"\s+", " ", text[i][a:m.end() + 120]), "relevant_yes_no": ""})
    stats = pd.DataFrame(rows, columns=["term", "emails_all", "emails_in_candidates", "idf", "status"])

    # Outputs
    RES.mkdir(exist_ok=True)
    cols = ["rank", "id", "date", "sender_person", "recipient_persons", "n_recipients", "subject",
            "thread_subject", "deals", "terms", "n_terms", "bm25"]
    cand[cols].to_parquet(RES / "step5_candidates.parquet", index=False)
    top = cand.head(100)[["rank", "date", "sender_person", "subject", "deals", "terms", "bm25"]].copy()
    top["date"] = top["date"].dt.date
    top["deals"] = top["deals"].str.join(", ")
    top["terms"] = top["terms"].str.join(", ")
    top.to_csv(RES / "step5_candidates_top100.csv", index=False)
    gone["date"] = gone["date"].dt.date
    gone.sort_values("date").to_csv(RES / "step5_after_the_fact.csv", index=False)
    stats.sort_values("emails_in_candidates", ascending=False).to_csv(RES / "step5_term_stats.csv", index=False)
    pd.DataFrame(samples).to_csv(RES / "step5_term_samples.csv", index=False)

    funnel = pd.DataFrame([
        ("5a", "Name an SPE vehicle or deal (same match as step 3)", n_all, n_named),
        ("5b", "Drop false matches: bare 'Rhythms' (not Enron's Rhythms shares or hedge), 'Raptor Center', "
               "'Pronghorn I/C'",
         n_named, len(named)),
        ("5c", "Drop after-the-fact emails: news, forwarded articles, document-preservation notices",
         len(named), len(cand)),
        ("5d", "(Info) candidates matching at least one kept search term (BM25 > 0)",
         len(cand), int((cand["bm25"] > 0).sum())),
    ], columns=["step", "what", "emails_in", "emails_out"])
    funnel.to_csv(RES / "funnel_step5.csv", index=False)

    print(funnel.to_string(index=False))
    print(f"false matches dropped: {n_named - len(named)} | after-the-fact dropped: {len(gone)} "
          f"({gone['reason'].value_counts().to_dict()})")
    print(f"terms scored: {len(all_terms) - len(dropped & set(all_terms))} of {len(all_terms)} | "
          f"avg email length {avgdl:.0f} words | {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
