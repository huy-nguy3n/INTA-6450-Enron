"""Step 2a: export every email from the course server to one local file.

Run once (about 10-30 minutes, depending on your connection):
    python scripts/02_export_emails.py

Output: data/raw/emails_raw.parquet  (not committed to git; too large)
Then run scripts/03_clean_emails.py.
"""
import json
import warnings
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from elasticsearch import Elasticsearch, helpers
from tqdm import tqdm

warnings.filterwarnings("ignore")

HOST = "http://18.188.56.207:9200"
INDEX = "enron"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "emails_raw.parquet"
BATCH = 20_000

SCHEMA = pa.schema([
    ("id", pa.string()), ("mailbox", pa.string()), ("date", pa.string()),
    ("sender", pa.string()), ("recipients", pa.string()), ("cc", pa.string()),
    ("bcc", pa.string()), ("subject", pa.string()), ("body", pa.string()),
])


def as_text(v):
    """Address fields may come back as a list or a string; store lists as JSON."""
    if v is None:
        return None
    if isinstance(v, list):
        return json.dumps(v)
    return str(v)


def to_row(hit):
    s = hit["_source"]
    _id = hit["_id"]
    return {
        "id": _id,
        "mailbox": _id.split("/", 1)[0],
        "date": as_text(s.get("date")),
        "sender": as_text(s.get("sender")),
        "recipients": as_text(s.get("recipients")),
        "cc": as_text(s.get("cc")),
        "bcc": as_text(s.get("bcc")),
        "subject": as_text(s.get("subject")),
        "body": as_text(s.get("body")),
    }


def main():
    es = Elasticsearch(HOST, timeout=120, max_retries=5, retry_on_timeout=True)
    total = es.count(index=INDEX)["count"]
    print(f"Exporting {total:,} emails from index '{INDEX}'")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".partial")

    writer = pq.ParquetWriter(tmp, SCHEMA, compression="zstd")
    buf, n = [], 0
    hits = helpers.scan(es, index=INDEX, query={"query": {"match_all": {}}},
                        size=2000, scroll="15m", request_timeout=120)
    for hit in tqdm(hits, total=total, unit="email"):
        buf.append(to_row(hit))
        if len(buf) >= BATCH:
            writer.write_table(pa.Table.from_pylist(buf, schema=SCHEMA))
            n += len(buf)
            buf = []
    if buf:
        writer.write_table(pa.Table.from_pylist(buf, schema=SCHEMA))
        n += len(buf)
    writer.close()
    tmp.replace(OUT)

    print(f"\nSaved {n:,} emails to {OUT}")
    if n != total:
        print(f"WARNING: server reports {total:,} emails but {n:,} were exported. Rerun the script.")


if __name__ == "__main__":
    main()
