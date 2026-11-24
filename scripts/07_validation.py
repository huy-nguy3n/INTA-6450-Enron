"""Step 7: validation and threshold tuning (Duc Huy).

Run after step 6:
    python scripts/07_validation.py

Question: does step 6's scoring put emails we already know are suspicious above emails we already
know are routine? Only pandas is needed: it reuses the sign similarities step 6 saved, so changing
the thresholds here does not rerun the embedding model.

1. Known-suspicious set ("positives"). Defined by a fixed rule written BEFORE looking at any scores:
   every step 5 candidate in the date window of a Powers Report event whose subject names that event.
   The five events and their Powers Report pages:
     E1 Rhythms unwind: letter agreement of Mar 22, 2000; "a huge windfall to Swap Sub and LJM1" (p. 89)
     E2 Talon / LJM2's $41 million: Talon could not hedge until LJM2 got its $41 million return (pp. 102-107)
     E3 Avici hedge back-dated "as of" Aug 3, 2000, the stock's all-time high, agreed in September (p. 108)
     E4 Raptor credit-capacity shortfall: daily tracking reports (pp. 110, 119, 121) and the Dec 22, 2000
        cross-guarantee that let Enron record no reserve for 2000 (p. 120)
     E5 Q1 2001 restructuring "as of March 26, 2001" that kept a $504 million loss off Q1 (pp. 121-125)
   Positives are not all smoking guns: an event window also holds logistics emails about that deal.
   So the main measure is per EVENT (does at least one of its emails pass?), not per email.

2. Known-routine set ("negatives"), also chosen by subject before looking at scores:
   - hard negatives: real SPE-deal emails that are only logistics (meetings, schedules, cash deposits,
     account set-up, confirmations, staffing)
   - easy negatives: false deal-name matches that survived step 5 (jokes, newsletters, "Blue Talon")

   Label check: every routine email that passed the tuned rule was then read in full. Subject-only
   labels can be wrong (an email titled "meeting" can be substantive); corrections are in AUDIT below,
   with the original label kept in the original_label column. Metrics use the checked labels.
   An email that fits two event windows counts once, under the first event.

   Step 4 bonuses: if results/step4_cohort.csv and results/step4_both_sides.csv exist, they are applied here
   (+0.5 each, as in step 6), so step 6 does not need to rerun its model. They change the ranking, not which
   emails pass.

3. Threshold sweep. For each TOP_PCT (sign present in the top X% of in-scope candidates) and MIN_SIGNS,
   recompute which emails pass, exactly as step 6 does. The choice rule, fixed before running:
     a) cover the most Powers Report events; then b) let through the fewest negatives;
     then c) give the thread count closest to 50 (the plan's review list), without exceeding 60.

Writes lists/validation_set.csv, results/step7_validation_detail.csv, results/step7_sweep.csv,
       results/step7_passing_emails.csv, results/step7_top_threads.csv, results/funnel_step7.csv
"""
import math
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(os.environ.get("ENRON_ROOT", Path(__file__).resolve().parent.parent))
RES = ROOT / "results"
LISTS = ROOT / "lists"
SIGNS = [f"S{i}" for i in range(1, 10)]
WEIGHTS = {s: 1.0 for s in SIGNS} | {"S5": 0.5}
TOP_PCTS = [5, 6, 7, 8, 10]
MIN_SIGNS_OPTIONS = [1.5, 2.0, 2.5]
TARGET_THREADS, MAX_THREADS = 50, 60

EVENTS = [  # id, name, start, end (inclusive), subject regex, Powers Report pages
    ("E1", "Rhythms unwind", "2000-03-01", "2000-03-31", r"rhythms|quarter end transactions|authorized trader", "89"),
    ("E2", "Talon / LJM2 $41 million", "2000-04-01", "2000-04-30", r"talon|swap docs", "102-107"),
    ("E3", "Avici hedge back-dated", "2000-08-31", "2000-09-30", r"avic|valuation date|vaulation date", "108"),
    ("E4", "Credit capacity and cross-guarantee", "2000-11-01", "2001-03-31", r"position report|cross-guarantee", "110, 119-121"),
    ("E5", "Q1 2001 restructuring", "2001-02-15", "2001-03-31", r"raptor|mariner|restructur|assignment", "121-125"),
]
HARD_NEG = re.compile(r"\b(meeting|lunch|dinner|schedule|office absence|deposits?|cash( apps| schedule)?|bank accounts|"
                      r"account set up|stock power|confirm desk|swap confirmations|have you left|mexico person)\b", re.I)
EASY_NEG = re.compile(r"one liners|funnies|some ting wong|farewell happy hour|wilcox plant|good answer|blue talon|"
                      r"information security executive|drue pearce|enron in action|tax department promotions|redrock", re.I)


AUDIT = {  # id: (checked label, note) -- from reading the full email after the first run
    "skilling-j/inbox/4.": ("substantive (mislabeled)", "Fastow to Skilling: complains LJM is disadvantaged as a "
                            "bidder for Enron Wind; 'Enron is back to one bidder (the lower one)'"),
    "kaminski-v/sent_items/2625.": ("substantive (mislabeled)", "Describes the March 2001 'fix-up': Raptor hedged "
                                    "Enron credit capacity down to $20/share; capacity fell to ($237MM)"),
    "shackleton-s/all_documents/3889.": ("routine (logistics)", "Confirmed routine: hedge proposal-sheet paperwork "
                                         "and a new Cayman entity's share details"),
    "sanders-r/sent_items/42.": ("routine (logistics)", "Confirmed routine: lawyers looking up a JEDI lawsuit"),
}


def build_validation_set(s):
    rows = []
    for ev, name, start, end, rx, pages in EVENTS:
        d0, d1 = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)
        m = s["in_scope"] & (s["date"] >= d0) & (s["date"] < d1) & s["subject"].str.contains(rx, case=False, regex=True)
        for r in s[m].itertuples():
            if any(x["id"] == r.id for x in rows):
                continue
            rows.append({"id": r.id, "label": "suspicious", "event": ev, "event_name": name,
                         "powers_pages": pages, "date": r.date.date(), "subject": r.subject})
    pos_ids = {r["id"] for r in rows}
    for r in s[s["in_scope"]].itertuples():
        if r.id in pos_ids:
            continue
        kind = "routine (false deal match)" if EASY_NEG.search(r.subject or "") else \
               "routine (logistics)" if HARD_NEG.search(r.subject or "") else None
        if kind:
            rows.append({"id": r.id, "label": kind, "event": "", "event_name": "", "powers_pages": "",
                         "date": r.date.date(), "subject": r.subject})
    val = pd.DataFrame(rows)
    val["original_label"] = val["label"]
    val["audit_note"] = ""
    for i, (lab, note) in AUDIT.items():
        val.loc[val["id"] == i, ["label", "audit_note"]] = [lab, note]
    return val


def score(s, top_pct, min_signs):
    """Same rule as step 6: a sign is present when the email is at or above the (100 - top_pct)
    percentile of in-scope candidates for that sign."""
    sims = s[[f"{x}_sim" for x in SIGNS]].to_numpy()
    ins = s["in_scope"].to_numpy()
    cut = np.percentile(sims[ins], 100 - top_pct, axis=0)
    present = sims >= cut
    w = np.array([WEIGHTS[x] for x in SIGNS])
    wcount = present @ w
    mean_present = np.where(present.any(axis=1),
                            (sims * present).sum(axis=1) / np.maximum(present.sum(axis=1), 1), 0.0)
    out = s[["id", "date", "sender_person", "subject", "thread_subject", "bm25", "in_scope"]].copy()
    out["weighted_signs"] = wcount
    out["score"] = wcount + 0.5 * s["in_cohort"].to_numpy() + 0.5 * s["both_sides"].to_numpy()
    out["mean_sim_present"] = mean_present.round(4)
    names = dict(zip(SIGNS, ["Quarter-end timing", "Hedge with own stock", "Insider on both sides",
                             "Side assurances", "Avoidance or secrecy", "Overridden controls",
                             "Capacity patching", "Windfall", "Equity loans or guarantees"]))
    out["signs_present"] = [", ".join(f"{x} {names[x]}" for x, p in zip(SIGNS, row) if p) for row in present]
    out["passes"] = (wcount >= min_signs) & ins
    ranked = out[out["in_scope"]].sort_values(["score", "mean_sim_present", "bm25"], ascending=False)
    out["rank"] = ranked.reset_index().reset_index().set_index("index")["level_0"].reindex(out.index) + 1
    return out


def threads(passing):
    p = passing.sort_values("rank")
    agg = (p.groupby("thread_subject", sort=False)
           .agg(best_rank=("rank", "first"), best_id=("id", "first"), subject=("subject", "first"),
                first_date=("date", "min"), last_date=("date", "max"), emails=("id", "size"),
                signs_present=("signs_present", "first"), score=("score", "first"))
           .sort_values("best_rank").reset_index())
    agg["thread_rank"] = range(1, len(agg) + 1)
    return agg


def main():
    s = pd.read_parquet(RES / "step6_sign_scores.parquet")
    s["subject"] = s["subject"].fillna("")
    if (RES / "step4_cohort.csv").exists() and (RES / "step4_both_sides.csv").exists():
        cohort = set(pd.read_csv(RES / "step4_cohort.csv")["person"])
        both = set(pd.read_csv(RES / "step4_both_sides.csv")["id"])
        e = pd.read_parquet(ROOT / "data" / "clean" / "emails_clean", columns=["id", "sender_person", "recipient_persons"],
                            filters=[("id", "in", list(s["id"]))]).set_index("id")
        s["in_cohort"] = [e.at[i, "sender_person"] in cohort or any(r in cohort for r in e.at[i, "recipient_persons"])
                          for i in s["id"]]
        s["both_sides"] = s["id"].isin(both)
        print(f"Step 4 bonuses applied: {int(s[s.in_scope].in_cohort.sum())} in-scope candidates touch the cohort, "
              f"{int(s[s.in_scope].both_sides.sum())} are in 'both sides' threads\n")
    val = build_validation_set(s)
    val.to_csv(LISTS / "validation_set.csv", index=False)
    print(val.groupby(["label", "event"]).size().to_string(), "\n")

    sweep = []
    for pct in TOP_PCTS:
        for ms in MIN_SIGNS_OPTIONS:
            o = score(s, pct, ms).merge(val[["id", "label", "event"]], on="id", how="left")
            pas = o[o["passes"]]
            n_thr = pas["thread_subject"].nunique()
            pos = o[o["label"] == "suspicious"]
            sweep.append({
                "top_pct": pct, "min_signs": ms, "passing_emails": len(pas), "threads": n_thr,
                "events_covered": pos[pos["passes"]]["event"].nunique(),
                "suspicious_passing": int(pos["passes"].sum()), "suspicious_total": len(pos),
                "logistics_passing": int(o[(o["label"] == "routine (logistics)") & o["passes"]].shape[0]),
                "false_match_passing": int(o[(o["label"] == "routine (false deal match)") & o["passes"]].shape[0]),
                "median_rank_suspicious": int(pos["rank"].median()),
                "median_rank_routine": int(o[o["label"].str.startswith("routine", na=False)]["rank"].median()),
            })
            nb = score(s.assign(in_cohort=False, both_sides=False), pct, ms).merge(val[["id", "label"]], on="id", how="left")
            sweep[-1]["median_rank_suspicious_no_network"] = int(nb[nb["label"] == "suspicious"]["rank"].median())
            sweep[-1]["median_rank_routine_no_network"] = int(nb[nb["label"].str.startswith("routine", na=False)]["rank"].median())
    sw = pd.DataFrame(sweep)
    sw["negatives_passing"] = sw["logistics_passing"] + sw["false_match_passing"]
    ok = sw[sw["threads"] <= MAX_THREADS].copy()
    ok["dist"] = (ok["threads"] - TARGET_THREADS).abs()
    best = ok.sort_values(["events_covered", "negatives_passing", "dist"], ascending=[False, True, True]).iloc[0]
    sw["chosen"] = (sw["top_pct"] == best["top_pct"]) & (sw["min_signs"] == best["min_signs"])
    sw.to_csv(RES / "step7_sweep.csv", index=False)
    print(sw.drop(columns=["negatives_passing"]).to_string(index=False), "\n")

    pct, ms = best["top_pct"], best["min_signs"]
    base = score(s, 5, 2.0).merge(val, on="id", how="left")
    o = score(s, pct, ms).merge(val, on="id", how="left")
    detail = o[o["label"].notna()].merge(base[["id", "passes", "rank"]], on="id", suffixes=("", "_step6"))
    detail = detail[["label", "event", "event_name", "powers_pages", "date_x", "subject_x", "id",
                     "rank_step6", "passes_step6", "rank", "passes", "weighted_signs", "signs_present"]]
    detail.columns = ["label", "event", "event_name", "powers_pages", "date", "subject", "id",
                      "rank_step6", "passes_step6", "rank_tuned", "passes_tuned", "weighted_signs", "signs_present"]
    detail.sort_values(["label", "event", "rank_tuned"]).to_csv(RES / "step7_validation_detail.csv", index=False)

    passing = o[o["passes"]].sort_values("rank")
    passing.drop(columns=["date_y", "subject_y"], errors="ignore").rename(
        columns={"date_x": "date", "subject_x": "subject"}).to_csv(RES / "step7_passing_emails.csv", index=False)
    th = threads(passing.rename(columns={"date_x": "date", "subject_x": "subject"}))
    th.to_csv(RES / "step7_top_threads.csv", index=False)
    in_scope = int(s["in_scope"].sum())
    pd.DataFrame([
        {"step": "7a", "what": "In-scope candidates from step 6", "emails_in": len(s), "emails_out": in_scope},
        {"step": "7b", "what": f"Tuned rule: sign = top {pct}%, pass at {ms}+ signs", "emails_in": in_scope,
         "emails_out": len(passing)},
        {"step": "7c", "what": "Grouped into threads (review list for step 8)", "emails_in": len(passing),
         "emails_out": len(th)},
    ]).to_csv(RES / "funnel_step7.csv", index=False)
    print(f"Chosen: TOP_PCT={pct}, MIN_SIGNS={ms} -> {len(passing)} emails in {len(th)} threads")


if __name__ == "__main__":
    main()
