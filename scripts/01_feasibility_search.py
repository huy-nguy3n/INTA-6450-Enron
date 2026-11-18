"""Day 1 feasibility check for the Enron group project.

Connects to the course Elasticsearch server, finds the email index and its
fields, then counts hits for the SPE terms and the backup California terms.
For each term it saves 10 sample hits so the group can judge whether the
results are real deal discussion or just newsletters.

Run from the repo root:  python scripts/01_feasibility_search.py
Output: results/feasibility_report.md and results/feasibility_counts.csv
"""
import csv
import sys
import warnings
from datetime import datetime
from pathlib import Path

from elasticsearch import Elasticsearch

warnings.filterwarnings("ignore")  # 7.x client prints deprecation noise

HOST = "http://18.188.56.207:9200"
SAMPLES_PER_TERM = 10
OUT_DIR = Path(__file__).resolve().parent.parent / "results"

# Topic A: SPE abuse (our main plan). Deal names come from the Powers Report.
SPE_TERMS = [
    "LJM", "LJM1", "LJM2", "Raptor", "Talon", "Timberwolf", "Porcupine",
    "Bobcat", "Chewco", "Rhythms", "Fastow", "Kopper", "Glisan",
    "credit capacity", "equity loan", "quarter end",
]
# Topic B: backup (Andrew's California congestion schemes).
CA_TERMS = [
    "Death Star", "load shift", "wheel out", "non-firm export",
    "Ricochet", "Fat Boy", "congestion",
]


def pick_index(es):
    """Use the index named on the command line, else the largest user index."""
    if len(sys.argv) > 1:
        return sys.argv[1]
    rows = es.cat.indices(format="json")
    rows = [r for r in rows if not r["index"].startswith(".")]
    rows.sort(key=lambda r: int(r.get("docs.count") or 0), reverse=True)
    print("Indices on the server:")
    for r in rows:
        print(f"  {r['index']:<30} {r.get('docs.count')} docs")
    return rows[0]["index"]


def flatten_fields(props, prefix=""):
    out = {}
    for name, spec in props.items():
        path = f"{prefix}{name}"
        if "properties" in spec:
            out.update(flatten_fields(spec["properties"], path + "."))
        else:
            out[path] = spec.get("type", "object")
    return out


def get_fields(es, index):
    mapping = es.indices.get_mapping(index=index)
    props = next(iter(mapping.values()))["mappings"].get("properties", {})
    return flatten_fields(props)


def phrase_query(term):
    # Search every text field, so we don't need to know field names yet.
    return {"multi_match": {"query": term, "type": "phrase",
                            "fields": ["*"], "lenient": True}}


def summarize(hit):
    """Short, readable version of one email for the report."""
    src = hit.get("_source", {})
    flat = {}

    def walk(d, p=""):
        for k, v in d.items():
            if isinstance(v, dict):
                walk(v, p + k + ".")
            else:
                flat[p + k] = v
    walk(src)
    # Show header-like fields first, then a slice of the longest text (the body).
    lines = []
    for k, v in flat.items():
        if any(w in k.lower() for w in ("subject", "from", "sender", "to", "date")):
            lines.append(f"- **{k}:** {str(v)[:150]}")
    texts = [str(v) for v in flat.values() if isinstance(v, str)]
    body = max(texts, key=len) if texts else ""
    frags = []
    for parts in hit.get("highlight", {}).values():
        frags.extend(parts)
    if frags:
        lines.append("- **match:** " + " ... ".join(frags[:2]).replace("\n", " ")[:400])
    lines.append("- **body start:** " + body.replace("\n", " ")[:300])
    return "\n".join(lines)


def main():
    es = Elasticsearch(HOST, timeout=60)
    print("Connected, server version", es.info()["version"]["number"])
    index = pick_index(es)
    fields = get_fields(es, index)
    total = es.count(index=index)["count"]
    print(f"\nUsing index '{index}' with {total:,} emails")
    print("Fields:", ", ".join(f"{k} ({v})" for k, v in fields.items()))

    OUT_DIR.mkdir(exist_ok=True)
    rows = []
    md = [f"# Feasibility search\n",
          f"Run {datetime.now():%Y-%m-%d %H:%M}, index `{index}`, {total:,} emails.\n",
          "## Fields\n", "\n".join(f"- `{k}` ({v})" for k, v in fields.items()), "\n"]

    for topic, terms in (("SPE", SPE_TERMS), ("California", CA_TERMS)):
        md.append(f"\n## {topic} terms\n")
        md.append("| Term | Hits |\n|---|---|")
        details = []
        for term in terms:
            q = phrase_query(term)
            n = es.count(index=index, body={"query": q})["count"]
            rows.append({"topic": topic, "term": term, "hits": n})
            md.append(f"| {term} | {n:,} |")
            print(f"  [{topic}] {term!r}: {n:,} hits")
            if n:
                res = es.search(index=index, size=SAMPLES_PER_TERM, body={
                    "query": q,
                    "highlight": {"fields": {"*": {}}, "require_field_match": False,
                                  "fragment_size": 160},
                })
                details.append(f"\n### {term} ({n:,} hits, first {len(res['hits']['hits'])})\n")
                for i, h in enumerate(res["hits"]["hits"], 1):
                    details.append(f"\n**{i}.** id `{h['_id']}`\n{summarize(h)}\n")
        md.extend(details)

    md.append("\n## Read the samples, then decide\n"
              "For each term, mark the 10 samples as deal discussion, newsletter/news, or other. "
              "If the SPE terms return real deal discussion, keep SPE. Otherwise switch to California.\n")
    (OUT_DIR / "feasibility_report.md").write_text("\n".join(md), encoding="utf-8")
    with open(OUT_DIR / "feasibility_counts.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["topic", "term", "hits"])
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved {OUT_DIR/'feasibility_report.md'} and feasibility_counts.csv")


if __name__ == "__main__":
    main()
