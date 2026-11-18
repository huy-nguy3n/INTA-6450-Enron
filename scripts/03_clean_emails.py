"""Step 2b: clean the exported emails and log the count after every rule.

Run after 02_export_emails.py:
    python scripts/03_clean_emails.py

Reads  data/raw/emails_raw.parquet
Writes data/clean/emails_clean/part-*.parquet (committed; each part under 50 MB for GitHub)
       results/funnel_step2.csv              (counts for the funnel log)
       results/step2_dropped_sample.csv      (100 dropped emails to spot-check by hand)
       results/step2_alias_review.csv        (address variants that may be the same person)

Optional input: lists/aliases.csv with columns alias,canonical (one row per email
address variant) to merge a person's addresses into one.
"""
import hashlib
import json
import os
import random
import re
from pathlib import Path

import pandas as pd

ROOT = Path(os.environ.get("ENRON_ROOT", Path(__file__).resolve().parent.parent))
RAW = ROOT / "data" / "raw" / "emails_raw.parquet"
OUT = ROOT / "data" / "clean" / "emails_clean"      # folder of parts; read with pd.read_parquet(OUT)
PART_ROWS = 25_000                                   # keeps each part well under GitHub's 100 MB limit
RES = ROOT / "results"
ALIAS_FILE = ROOT / "lists" / "aliases.csv"
DEALS_FILE = ROOT / "lists" / "deals.txt"        # one deal name per line (step 3); defaults below

# An email naming one of these is never dropped as a mass email or newsletter,
# because SPE updates (e.g. Raptor position reports) often went to 25+ people.
DEFAULT_DEALS = ["LJM", "LJM1", "LJM2", "Raptor", "Talon", "Timberwolf", "Porcupine",
                 "Bobcat", "Chewco", "Rhythms", "JEDI"]

NEAR_DUP_HOURS = 24                               # same subject+body within this many hours = same email
NEAR_DUP_MIN_BODY = 50                            # only for bodies at least this long
MASS_LIMIT = 25                                   # more recipients than this = mass email
VALID_DATES = ("1998-01-01", "2003-01-01")        # anything outside = corrupted date
WINDOW = ("1999-06-01", "2002-01-01")             # LJM1 approval (June 1999) through Dec 2001
SEED = 42

# Sender address words that mark announcements, newsletters and automated mail.
BULK_TOKENS = {"announcement", "announcements", "newsletter", "news", "mailer", "noreply",
               "no-reply", "donotreply", "digest", "bulletin", "alerts", "subscriptions",
               "webmaster", "postmaster", "mailer-daemon", "messaging", "listserv"}
BULK_SENDERS = {"enron.announcements@enron.com", "office.chairman@enron.com",
                "announcements.enron@enron.com"}
# Recipient addresses that are whole-company distribution lists.
LIST_RECIPIENT = re.compile(r"^(all[._-]|.*everyone|.*worldwide|.*all[._-]?employees)", re.I)

# Where quoted or forwarded text starts. The earliest match is cut off for body_new.
QUOTE_START = re.compile(
    r"-{2,}\s*Original Message\s*-{2,}"
    r"|-{2,}\s*Forwarded by"
    r"|^\s*From:[^\n]*\n\s*(?:Sent|Date|To):"
    r"|^[^\n]*?\d{1,2}/\d{1,2}/\d{2,4}\s+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)\s*\n?\s*(?:To|cc):"
    r"|^\s*>"
    r"|^--\s*$",
    re.M | re.I,
)
QP = {"=20": " ", "=09": "\t", "=3D": "="}


def fix_qp(text):
    """Undo quoted-printable leftovers like '=20' and soft line breaks."""
    if not isinstance(text, str):
        return ""
    text = text.replace("=\r\n", "").replace("=\n", "")
    return re.sub(r"=(?:20|09|3D)", lambda m: QP[m.group(0)], text)


def parse_addrs(v):
    if not isinstance(v, str) or not v.strip():
        return []
    v = v.strip()
    if v.startswith("["):
        try:
            items = json.loads(v)
        except ValueError:
            items = re.split(r"[,;]", v.strip("[]"))
    else:
        items = re.split(r"[,;]", v)
    out = []
    for a in items:
        a = str(a).strip().strip("'\"<>").strip().lower()
        if a:
            out.append(a)
    return out


def norm(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


def own_text(body):
    m = QUOTE_START.search(body)
    return body[:m.start()].strip() if m else body.strip()


def is_bulk_sender(addr):
    if addr in BULK_SENDERS:
        return True
    local = addr.split("@", 1)[0]
    return any(t in BULK_TOKENS for t in re.split(r"[._+]", local))


def deal_pattern():
    deals = DEFAULT_DEALS
    if DEALS_FILE.exists():
        extra = [l.strip() for l in DEALS_FILE.read_text().splitlines() if l.strip() and not l.startswith("#")]
        deals = sorted(set(deals) | set(extra))
    return re.compile(r"\b(" + "|".join(re.escape(d) for d in deals) + r")\b", re.I)


def thread_subject(s):
    s = s if isinstance(s, str) else ""
    return re.sub(r"^\s*((re|fw|fwd)\s*:\s*)+", "", s, flags=re.I).strip().lower()


def build_alias_map(addresses):
    """first.m.last@enron.com -> first.last@enron.com when the short form exists,
    plus any rows in lists/aliases.csv."""
    amap = {}
    known = set(addresses)
    for a in known:
        local, _, dom = a.partition("@")
        parts = local.split(".")
        if dom == "enron.com" and len(parts) == 3 and len(parts[1]) == 1:
            short = f"{parts[0]}.{parts[2]}@{dom}"
            if short in known:
                amap[a] = short
    if ALIAS_FILE.exists():
        extra = pd.read_csv(ALIAS_FILE)
        for alias, canon in zip(extra["alias"].str.lower(), extra["canonical"].str.lower()):
            amap[alias.strip()] = canon.strip()
    return amap


def alias_review(df, amap):
    """List Enron addresses that share a last name and first initial, for a person to check."""
    counts = pd.Series([a for lst in df["all_addrs"] for a in lst] + df["sender"].tolist()).value_counts()
    rows = []
    for addr, n in counts.items():
        local, _, dom = addr.partition("@")
        parts = local.split(".")
        if dom == "enron.com" and len(parts) >= 2 and n >= 20 and addr not in amap:
            rows.append({"key": f"{parts[0][:1]}.{parts[-1]}", "address": addr, "emails": n})
    rev = pd.DataFrame(rows)
    if rev.empty:
        return rev
    multi = rev.groupby("key")["address"].transform("nunique") > 1
    return rev[multi].sort_values(["key", "emails"], ascending=[True, False])


def main():
    funnel = []

    def log(step, what, n_in, n_out):
        funnel.append({"step": step, "what": what, "emails_in": n_in, "emails_out": n_out})
        print(f"{step:<4} {what:<45} {n_in:>9,} -> {n_out:>9,}")

    df = pd.read_parquet(RAW)
    if "mailbox" not in df.columns:
        df["mailbox"] = df["id"].str.split("/").str[0]
    n0 = len(df)
    log("2a", "Exported from server", n0, n0)

    # Clean text and parse addresses
    df["body"] = [fix_qp(b) for b in df["body"].tolist()]
    df["subject"] = df["subject"].fillna("").astype(str)
    df["sender"] = [(parse_addrs(s) or [""])[0] for s in df["sender"].tolist()]
    for col in ("recipients", "cc", "bcc"):
        df[col] = [parse_addrs(v) for v in df[col].tolist()]

    # 1. Remove duplicates: same sender, date, subject and body (copies sit in several folders)
    df["dup_key"] = [hashlib.sha1("|".join([s, str(d), norm(sub), norm(b)]).encode()).hexdigest()
                     for s, d, sub, b in zip(df["sender"], df["date"], df["subject"], df["body"])]
    df = df.sort_values("id")
    copies = df.groupby("dup_key").agg(copies=("id", "size"))
    mailboxes = df.groupby("dup_key")["mailbox"].unique().map(lambda a: sorted(a))
    df = df.drop_duplicates("dup_key", keep="first").set_index("dup_key")
    df["copies"] = copies["copies"]
    df["mailboxes"] = mailboxes
    df = df.reset_index()
    log("2b", "Remove duplicate copies", n0, len(df))

    # 2. Separate the sender's own text from quoted replies and forwards
    df["body_new"] = [own_text(b) for b in df["body"].tolist()]
    df["is_forward_only"] = df["body_new"].str.len() == 0

    # 3. Drop corrupted dates
    df["date"] = pd.to_datetime(df["date"], utc=True, errors="coerce")
    n_in = len(df)
    ok = df["date"].between(pd.Timestamp(VALID_DATES[0], tz="UTC"), pd.Timestamp(VALID_DATES[1], tz="UTC"))
    df = df[ok]
    log("2c", "Drop missing or corrupted dates", n_in, len(df))

    # 3b. Remove near-duplicates: the same email stored with a time-zone-shifted
    # timestamp or a sender address variant (same subject and body within 24 hours)
    n_in = len(df)
    nb = df["body"].map(norm)
    df["near_key"] = [hashlib.sha1(f"{norm(sub)}|{b}".encode()).hexdigest() if len(b) >= NEAR_DUP_MIN_BODY else k
                      for sub, b, k in zip(df["subject"], nb, df["dup_key"])]
    df = df.sort_values(["near_key", "date"])
    gap = df["date"].diff() > pd.Timedelta(hours=NEAR_DUP_HOURS)
    new_cluster = (df["near_key"] != df["near_key"].shift()) | gap
    df["cluster"] = new_cluster.cumsum()
    agg_copies = df.groupby("cluster")["copies"].sum()
    agg_boxes = df.groupby("cluster")["mailboxes"].agg(lambda x: sorted({m for lst in x for m in lst}))
    df = df[new_cluster].copy()
    df["copies"] = df["cluster"].map(agg_copies)
    df["mailboxes"] = df["cluster"].map(agg_boxes)
    df = df.drop(columns=["near_key", "cluster"])
    log("2d", "Remove near-duplicates (time zone shifts)", n_in, len(df))

    # 4. Drop mass emails and newsletters (and save a sample to spot-check)
    df["all_addrs"] = [sorted(set(r + c + b)) for r, c, b in zip(df["recipients"], df["cc"], df["bcc"])]
    df["n_recipients"] = df["all_addrs"].str.len()
    to_list = [any(LIST_RECIPIENT.match(a) for a in addrs) for addrs in df["all_addrs"]]
    reason = pd.Series("", index=df.index)
    reason[df["n_recipients"] > MASS_LIMIT] = f"more than {MASS_LIMIT} recipients"
    reason[pd.Series(to_list, index=df.index) & (reason == "")] = "sent to a company-wide list"
    bulk = df["sender"].map(is_bulk_sender)
    reason[bulk & (reason == "")] = "newsletter or announcement sender"
    deals = deal_pattern()
    names_deal = pd.Series([bool(deals.search(f"{s} {b}")) for s, b in zip(df["subject"], df["body"])],
                           index=df.index)
    kept_for_deal = (reason != "") & names_deal
    df["kept_for_deal_name"] = kept_for_deal
    reason[kept_for_deal] = ""
    dropped = df[reason != ""].assign(reason=reason[reason != ""])
    n_in = len(df)
    df = df[reason == ""]
    log("2e", "Drop mass emails, lists, newsletters", n_in, len(df))
    print(f"     kept {int(kept_for_deal.sum()):,} that would have been dropped because they name an SPE deal")
    RES.mkdir(exist_ok=True)
    sample = dropped.sample(min(100, len(dropped)), random_state=SEED)
    sample = sample[["id", "date", "sender", "n_recipients", "subject", "reason"]].assign(relevant_yes_no="", note="")
    spot = RES / "step2_dropped_sample.csv"
    if spot.exists():  # keep labels already filled in by hand
        old = pd.read_csv(spot, dtype=str).fillna("")
        for col in ("relevant_yes_no", "note"):
            if col in old.columns:
                sample[col] = sample["id"].map(dict(zip(old["id"], old[col]))).fillna("")
    sample.to_csv(spot, index=False)

    # 5. Merge each person's address variants
    amap = build_alias_map(set(df["sender"]) | {a for lst in df["all_addrs"] for a in lst})
    df["sender_person"] = df["sender"].map(lambda a: amap.get(a, a))
    df["recipient_persons"] = [sorted({amap.get(a, a) for a in lst}) for lst in df["all_addrs"]]
    alias_review(df, amap).to_csv(RES / "step2_alias_review.csv", index=False)
    print(f"     merged {len(amap):,} address variants into one person each")

    # 6. Keep the investigation window (2002 SPE emails saved separately for context)
    n_in = len(df)
    late = df[(df["date"] >= pd.Timestamp(WINDOW[1], tz="UTC"))]
    late = late[[bool(deals.search(f"{s} {b}")) for s, b in zip(late["subject"], late["body"])]]
    late[["id", "date", "sender", "subject"]].sort_values("date").to_csv(RES / "step2_spe_after_window.csv", index=False)
    df = df[(df["date"] >= pd.Timestamp(WINDOW[0], tz="UTC")) & (df["date"] < pd.Timestamp(WINDOW[1], tz="UTC"))]
    log("2f", "Keep June 1999 - Dec 2001", n_in, len(df))

    # Save
    df["thread_subject"] = df["subject"].map(thread_subject)
    cols = ["id", "mailbox", "mailboxes", "copies", "date", "sender", "sender_person",
            "recipients", "cc", "bcc", "recipient_persons", "n_recipients",
            "subject", "thread_subject", "body", "body_new", "is_forward_only", "kept_for_deal_name"]
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("part-*.parquet"):
        old.unlink()
    out = df[cols].sort_values("date").reset_index(drop=True)
    for i, start in enumerate(range(0, len(out), PART_ROWS)):
        out.iloc[start:start + PART_ROWS].to_parquet(OUT / f"part-{i:02d}.parquet", index=False,
                                                     compression="zstd")
    pd.DataFrame(funnel).to_csv(RES / "funnel_step2.csv", index=False)
    print(f"\nSaved {len(df):,} clean emails to {OUT}")
    print("Counts: results/funnel_step2.csv | spot-check: results/step2_dropped_sample.csv"
          " | aliases: results/step2_alias_review.csv")


if __name__ == "__main__":
    main()
