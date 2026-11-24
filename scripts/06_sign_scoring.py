"""Step 6: sign scoring and combining (Andrew).

Run after step 5 (and step 4, if its files exist):
    pip install -r requirements.txt
    python scripts/06_sign_scoring.py
The first run downloads the model (about 440 MB) and embeds every passage, which took about 17 minutes on
an Intel MacBook. Embeddings are cached in data/cache/ (not in git), so later runs, for example after
editing a sign description or a threshold, take well under a minute.

Intel Macs can't run PyTorch above 2.2, so requirements.txt pins versions that work with it
(sentence-transformers 3.0.1, transformers 4.44.2, numpy < 2, pandas < 3, pyarrow 17).

What it does
1. Reads the step 5 candidates and their full text (subject + body, forwards included).
2. Splits each email into passages of about 120 words with 60 words of overlap, so a sign buried in a
   long email is not diluted by the rest of it.
3. Turns every passage and every sign description (lists/sign_descriptions.csv) into an embedding with
   the pretrained Sentence-Transformers model all-mpnet-base-v2. An embedding is a list of numbers that
   captures what a text means, so texts with similar meaning get similar numbers even with no words in
   common. An email's score for a sign is the highest cosine similarity between the sign description and
   any of its passages (1 = same meaning, 0 = unrelated).
4. Scope: emails sent on or after Oct 16, 2001, the day Enron announced its third-quarter losses and the
   $1.2 billion equity reduction tied to LJM, are set aside as after-the-fact. Inside Enron, those weeks
   are full of meeting notices, SEC-inquiry memos and analyst calls that summarize the LJM story, so they
   match every sign without being the conduct itself (the definition excludes after-the-fact discussion).
   In a first run with them included, they took 29 of the 52 passing spots. They are still scored and
   saved to results/step6_after_disclosure.csv for reviewers, but are not ranked.
5. A sign counts as present when an in-scope email is in the top 5% of in-scope candidates for that sign
   (TOP_PCT; tuned in step 7).
6. Combine (group plan): every candidate already names an SPE deal (step 5). An email passes when its signs
   add up to at least 2 (MIN_SIGNS), with avoidance (S5) counting as half a sign. Ranking score = weighted
   sign count + 0.5 if a sender or recipient is in the step 4 cohort + 0.5 for a step 4 "both sides"
   thread. Ties are broken by the average similarity of the signs present, then BM25.
   The step 4 bonuses apply only if results/step4_cohort.csv (column: person) and
   results/step4_both_sides.csv (column: id) exist; otherwise the script says so and skips them.
7. Groups passing emails by thread (thread_subject) and ranks threads by their best email, for step 7.

Reads  results/step5_candidates.parquet, data/clean/emails_clean, lists/sign_descriptions.csv,
       results/step4_cohort.csv and results/step4_both_sides.csv (optional)
Writes results/step6_sign_scores.parquet   every candidate: similarity, present/absent and best passage per sign
       results/step6_passing_emails.csv     in-scope emails with 2+ signs, ranked, with the matching passages
       results/step6_top_threads.csv        threads ranked by their best passing email (top 50, for step 7)
       results/step6_after_disclosure.csv   after-the-fact emails that would pass, for reference only
       results/step6_thresholds.csv         the top-5% cut-off for each sign
       results/funnel_step6.csv             counts for the funnel log
       data/cache/step6_embeddings.parquet  passage embeddings (cache; git-ignored)
"""
import os
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(os.environ.get("ENRON_ROOT", Path(__file__).resolve().parent.parent))
CLEAN = ROOT / "data" / "clean" / "emails_clean"
LISTS = ROOT / "lists"
RES = ROOT / "results"
CACHE = ROOT / "data" / "cache" / "step6_embeddings.parquet"
MODEL = "sentence-transformers/all-mpnet-base-v2"
PASSAGE_WORDS, OVERLAP = 120, 60
MAX_PASSAGES = 60                       # per email; longer emails are cut (logged)
DISCLOSURE = pd.Timestamp("2001-10-16", tz="UTC")   # Q3 2001 loss and LJM equity-reduction announcement
TOP_PCT = 5                             # a sign is present in the top 5% of in-scope candidates for it
MIN_SIGNS = 1.5                         # weighted signs needed to pass (was 2; tuned in step 7, see results/step7_sweep.csv)
COHORT_BONUS, BOTH_SIDES_BONUS = 0.5, 0.5
TOP_THREADS = 50


def passages(text):
    words = text.split()
    if not words:
        return [""]
    step = PASSAGE_WORDS - OVERLAP
    out = [" ".join(words[i:i + PASSAGE_WORDS]) for i in range(0, max(len(words) - OVERLAP, 1), step)]
    return out[:MAX_PASSAGES]


def embed(ids, texts, model_box):
    """Embeddings for (id, passage) pairs, reusing data/cache when the same passage was embedded before."""
    keys = pd.DataFrame({"id": ids, "passage": texts})
    cached = pd.read_parquet(CACHE) if CACHE.exists() else pd.DataFrame(columns=["id", "passage", "model", "emb"])
    cached = cached[cached["model"] == MODEL]
    merged = keys.merge(cached[["id", "passage", "emb"]].drop_duplicates(["id", "passage"]),
                        on=["id", "passage"], how="left")
    todo = merged["emb"].isna().to_numpy()
    print(f"passages: {len(keys):,} | cached: {(~todo).sum():,} | to embed: {todo.sum():,}")
    if todo.any():
        new = model_box().encode(merged.loc[todo, "passage"].tolist(), batch_size=32,
                                 normalize_embeddings=True, show_progress_bar=True)
        merged.loc[todo, "emb"] = pd.Series(list(new), index=merged.index[todo])
        add = merged.loc[todo, ["id", "passage", "emb"]].assign(model=MODEL)
        add["emb"] = add["emb"].map(lambda v: np.asarray(v, dtype=np.float32))
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        pd.concat([cached, add], ignore_index=True).to_parquet(CACHE, index=False)
    return np.vstack(merged["emb"].map(lambda v: np.asarray(v, dtype=np.float32)).to_list())


def main():
    t0 = time.time()
    cand = pd.read_parquet(RES / "step5_candidates.parquet")
    body = pd.read_parquet(CLEAN, columns=["id", "body"])
    cand = cand.merge(body, on="id", how="left").reset_index(drop=True)
    signs = pd.read_csv(LISTS / "sign_descriptions.csv")
    n, k = len(cand), len(signs)

    # Passages
    texts = (cand["subject"].fillna("") + ". " + cand["body"].fillna("")).map(lambda t: re.sub(r"\s+", " ", t))
    plist = [passages(t) for t in texts]
    owner = np.repeat(np.arange(n), [len(p) for p in plist])
    flat = [p for ps in plist for p in ps]
    n_cut = sum(len(t.split()) > PASSAGE_WORDS + (MAX_PASSAGES - 1) * (PASSAGE_WORDS - OVERLAP) for t in texts)

    # Embeddings (model loaded only if something is not cached yet)
    loaded = {}

    def model_box():
        if "m" not in loaded:
            from sentence_transformers import SentenceTransformer
            loaded["m"] = SentenceTransformer(MODEL)
        return loaded["m"]

    pe = embed(cand["id"].to_numpy()[owner], flat, model_box)
    se = model_box().encode(signs["description"].tolist(), normalize_embeddings=True)
    sim = pe @ np.asarray(se, dtype=np.float32).T                     # passages x signs

    best = np.full((n, k), -1.0)
    best_p = np.zeros((n, k), dtype=int)
    for j in range(len(flat)):
        i = owner[j]
        upd = sim[j] > best[i]
        best[i, upd] = sim[j, upd]
        best_p[i, upd] = j

    # Scope and signs present (cut-offs from in-scope emails only)
    in_scope = (pd.to_datetime(cand["date"]) < DISCLOSURE).to_numpy()
    cut = np.percentile(best[in_scope], 100 - TOP_PCT, axis=0)
    present = best >= cut
    weights = signs["weight"].to_numpy()
    wcount = (present * weights).sum(axis=1)

    # Step 4 bonuses, if available
    notes = []
    in_cohort = np.zeros(n, dtype=bool)
    both = np.zeros(n, dtype=bool)
    if (RES / "step4_cohort.csv").exists():
        people = set(pd.read_csv(RES / "step4_cohort.csv")["person"].str.lower())
        in_cohort = np.array([(s or "").lower() in people or any(r.lower() in people for r in (rs if rs is not None else []))
                              for s, rs in zip(cand["sender_person"], cand["recipient_persons"])])
    else:
        notes.append("results/step4_cohort.csv not found: cohort bonus skipped")
    if (RES / "step4_both_sides.csv").exists():
        both = cand["id"].isin(set(pd.read_csv(RES / "step4_both_sides.csv")["id"])).to_numpy()
    else:
        notes.append("results/step4_both_sides.csv not found: both-sides bonus skipped")

    mean_present = np.where(present.any(axis=1),
                            (best * present).sum(axis=1) / np.maximum(present.sum(axis=1), 1), 0)
    score = wcount + COHORT_BONUS * in_cohort + BOTH_SIDES_BONUS * both

    # Per-email table
    out = cand[["rank", "id", "date", "sender_person", "subject", "thread_subject", "deals", "bm25"]].rename(
        columns={"rank": "bm25_rank"})
    for c, s in enumerate(signs["sign"]):
        out[f"{s}_sim"] = best[:, c].round(4)
        out[f"{s}_present"] = present[:, c]
        out[f"{s}_passage"] = [flat[j] for j in best_p[:, c]]
    out["in_scope"] = in_scope
    out["weighted_signs"] = wcount
    out["in_cohort"] = in_cohort
    out["both_sides"] = both
    out["score"] = score
    out["mean_sim_present"] = mean_present.round(4)
    out["signs_present"] = [", ".join(f"{s} {nm}" for s, nm, p in zip(signs["sign"], signs["name"], row) if p)
                            for row in present]
    out["passes"] = (wcount >= MIN_SIGNS) & in_scope
    RES.mkdir(exist_ok=True)
    out.to_parquet(RES / "step6_sign_scores.parquet", index=False)

    def table(rows):
        t = rows.sort_values(["score", "mean_sim_present", "bm25"], ascending=False).copy()
        t["evidence_passages"] = ["\n".join(f"[{s}] {r[f'{s}_passage'][:300]}" for s in signs["sign"]
                                            if r[f"{s}_present"]) for _, r in t.iterrows()]
        t["date"] = pd.to_datetime(t["date"]).dt.date
        t["deals"] = t["deals"].map(lambda d: ", ".join(d))
        return t

    passing = table(out[out["passes"]])
    passing["step6_rank"] = range(1, len(passing) + 1)
    cols = ["step6_rank", "date", "sender_person", "subject", "signs_present", "weighted_signs", "in_cohort",
            "both_sides", "score", "mean_sim_present", "bm25", "deals", "id", "thread_subject", "evidence_passages"]
    passing[cols].to_csv(RES / "step6_passing_emails.csv", index=False)
    later = table(out[(~out["in_scope"]) & (out["weighted_signs"] >= MIN_SIGNS)])
    later[[c for c in cols if c != "step6_rank"]].to_csv(RES / "step6_after_disclosure.csv", index=False)

    # Threads: rank by best email in the thread
    th = passing.copy()
    th["thread"] = th["thread_subject"].fillna("").str.lower().str.strip()
    th["thread"] = th["thread"].where(th["thread"] != "", th["id"])
    agg = (th.sort_values("step6_rank").groupby("thread", sort=False)
           .agg(best_rank=("step6_rank", "first"), best_id=("id", "first"), subject=("subject", "first"),
                first_date=("date", "min"), last_date=("date", "max"), emails=("id", "size"),
                signs_present=("signs_present", "first"), score=("score", "first"))
           .sort_values("best_rank").reset_index())
    agg["thread_rank"] = range(1, len(agg) + 1)
    agg.head(TOP_THREADS).to_csv(RES / "step6_top_threads.csv", index=False)

    pd.DataFrame({"sign": signs["sign"], "name": signs["name"], "weight": weights,
                  f"top_{TOP_PCT}pct_cutoff": cut.round(4),
                  "in_scope_emails_present": (present & in_scope[:, None]).sum(axis=0)}
                 ).to_csv(RES / "step6_thresholds.csv", index=False)

    funnel = pd.DataFrame([
        ("6a", "Step 5 candidates scored against the 9 signs", n, n),
        ("6b", "Set aside emails sent on or after Oct 16, 2001 (after-the-fact)", n, int(in_scope.sum())),
        ("6c", f"SPE mention plus {MIN_SIGNS}+ signs (avoidance = half a sign; sign = top {TOP_PCT}%)",
         int(in_scope.sum()), len(passing)),
        ("6d", "Grouped into threads", len(passing), len(agg)),
    ], columns=["step", "what", "emails_in", "emails_out"])
    funnel.to_csv(RES / "funnel_step6.csv", index=False)

    print(funnel.to_string(index=False))
    print(f"emails cut at {MAX_PASSAGES} passages: {n_cut} | {time.time() - t0:.0f}s")
    for note in notes:
        print("note:", note)


if __name__ == "__main__":
    main()
