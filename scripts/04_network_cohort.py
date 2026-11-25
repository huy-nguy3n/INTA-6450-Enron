"""Step 4: network - find the SPE cohort and flag "both sides" threads (done by Duc Huy).

Run after step 3:
    python scripts/04_network_cohort.py      (about 1 minute; needs networkx and matplotlib)

1. Graph: one node per person (step 2's merged addresses), one undirected edge per pair who emailed each
   other, weighted by the number of emails between them (206,607 clean emails).
2. Seeds: every person in lists/people.csv with an address (35 people).
3. Louvain community detection (Blondel et al. 2008; networkx, seed 42). The plan said "take the community with
   the most seeds", but the seeds split into two large communities: leadership/finance/risk/legal (Fastow,
   Glisan, Causey, Buy, Skilling, McMahon, Watkins) and the Raptor working group (Shackleton, Cook, Siurek,
   McKillop, LJM Investments staff). Taking one would drop the other, so the region is every community
   holding at least 25% of the seeds.
4. Betweenness centrality (Freeman 1977) inside that region, with distance = 1 / email count so frequent contacts
   are close. Approximated from 1,000 sampled source nodes (seed 42); exact betweenness on 7,700 people is slow.
5. Cohort = seeds + people ranked in the top 15% for betweenness who also emailed at least 2 seeds.
   (Plan change: most people have betweenness 0, so a value cut-off at the 85th percentile kept almost everyone;
   the cut is now by rank. The 2-seed rule keeps central-but-unrelated people, such as IT help desks, out.)
   System addresses (no.address@, 40enron@, addresses with no name) are removed and listed.
6. "Both sides" flag: a thread (same subject in the same calendar quarter; one-word subjects count as their own
   thread) whose senders and recipients include both an Enron control person (people.csv side = Enron and a role
   in accounting, risk, legal, treasury, approvals or audit) and an LJM-linked person (side = LJM or both, or an
   @ljminvestments.com address). Every email in such a thread is flagged.

Writes results/step4_cohort.csv (column person, used by steps 6-7), results/step4_cohort_removed.csv,
       results/step4_both_sides.csv (column id, used by steps 6-7), results/step4_network.png,
       results/funnel_step4.csv
"""
import collections
import math
import os
import re
import sys
from pathlib import Path

# Louvain iterates over Python sets, whose order changes between runs unless the hash seed is fixed.
# Restart once with a fixed seed so every run gives the same communities and cohort.
if os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable] + sys.argv)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

ROOT = Path(os.environ.get("ENRON_ROOT", Path(__file__).resolve().parent.parent))
CLEAN = ROOT / "data" / "clean" / "emails_clean"
RES = ROOT / "results"
SEED_SHARE = 0.25          # a community joins the region if it holds this share of the seeds
TOP_PCT = 15               # betweenness rank cut-off
MIN_SEED_CONTACTS = 2
BETWEENNESS_SAMPLES = 1000
SYSTEM = re.compile(r"^(\.|no\.address|40enron|.*announce|.*mailer|.*administration|.*admin\b)|^[^a-z]*@", re.I)
CONTROL_ROLE = re.compile(r"account|risk|counsel|lawyer|legal|treasur|approv|andersen|audit", re.I)
BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#b8b6ae"   # validated categorical slots 1-2 + neutral
INK, INK2 = "#0b0b0b", "#52514e"


def build_graph(d):
    w = collections.Counter()
    for s, rs in zip(d["sender_person"], d["recipient_persons"]):
        if not s:
            continue
        for r in rs:
            if r and r != s:
                w[tuple(sorted((s, r)))] += 1
    g = nx.Graph()
    g.add_weighted_edges_from((a, b, n) for (a, b), n in w.items())
    return g


def main():
    d = pd.read_parquet(CLEAN, columns=["id", "date", "sender_person", "recipient_persons", "thread_subject"])
    people = pd.read_csv(ROOT / "lists" / "people.csv")
    people["email"] = people["email"].str.lower()
    g = build_graph(d)
    seeds = [e for e in people["email"].dropna() if e in g]
    S = set(seeds)
    print(f"Graph: {g.number_of_nodes():,} people, {g.number_of_edges():,} pairs; seeds in graph: {len(seeds)}")

    comms = nx.community.louvain_communities(g, weight="weight", seed=42)
    cid = {n: i for i, c in enumerate(comms) for n in c}
    per = collections.Counter(cid[s] for s in seeds)
    keep = sorted(c for c, n in per.items() if n >= SEED_SHARE * len(seeds))
    region = set().union(*[comms[c] for c in keep])
    print(f"Louvain: {len(comms)} communities; region = communities {keep} "
          f"({len(region):,} people, {sum(per[c] for c in keep)} of {len(seeds)} seeds)")

    h = g.subgraph(region).copy()
    for _, _, a in h.edges(data=True):
        a["dist"] = 1.0 / a["weight"]
    bc = nx.betweenness_centrality(h, k=min(BETWEENNESS_SAMPLES, len(h)), weight="dist", seed=42)
    non = {n: v for n, v in bc.items() if n not in S}
    top = sorted(non, key=lambda n: -non[n])[:math.ceil(TOP_PCT / 100 * len(non))]
    contacts = {n: sum(1 for x in g[n] if x in S) for n in g}
    picked = [n for n in top if contacts[n] >= MIN_SEED_CONTACTS]
    removed = [n for n in picked if SYSTEM.match(n)]
    cohort = sorted(S | (set(picked) - set(removed)))

    info = people.set_index("email")
    rows = [{"person": n, "seed": n in S, "side": info["side"].get(n, ""), "role": info["role"].get(n, ""),
             "community": cid[n], "betweenness": round(bc.get(n, 0.0), 5), "seed_contacts": contacts[n]}
            for n in cohort]
    co = pd.DataFrame(rows).sort_values(["seed", "betweenness"], ascending=False)
    co.to_csv(RES / "step4_cohort.csv", index=False)
    pd.DataFrame({"person": removed, "reason": "system or shared address, not a person"}).to_csv(
        RES / "step4_cohort_removed.csv", index=False)
    C = set(cohort)
    touches = [s in C or any(r in C for r in rs) for s, rs in zip(d["sender_person"], d["recipient_persons"])]
    print(f"Cohort: {len(cohort)} people ({len(S)} seeds + {len(cohort) - len(S)} others; "
          f"{len(removed)} system addresses removed); emails touching it: {sum(touches):,}")

    # Both sides
    control = set(people[(people["side"] == "Enron") & people["role"].fillna("").str.contains(CONTROL_ROLE)]["email"].dropna())
    ljm = set(people[people["side"].isin(["LJM", "both"])]["email"].dropna())
    is_ljm = lambda p: p in ljm or p.endswith("@ljminvestments.com")
    q = d["date"].dt.year.astype(str) + "Q" + d["date"].dt.quarter.astype(str)
    multi = d["thread_subject"].fillna("").str.split().str.len() >= 2
    d["thread_key"] = (d["thread_subject"] + " | " + q).where(multi, d["id"])
    parts = collections.defaultdict(set)
    for k, s, rs in zip(d["thread_key"], d["sender_person"], d["recipient_persons"]):
        parts[k].add(s); parts[k].update(rs)
    both_keys = {k for k, ps in parts.items() if ps & control and any(is_ljm(p) for p in ps if p)}
    bs = d[d["thread_key"].isin(both_keys)][["id", "thread_key"]].copy()
    bs["control_people"] = bs["thread_key"].map(lambda k: "; ".join(sorted(parts[k] & control)))
    bs["ljm_people"] = bs["thread_key"].map(lambda k: "; ".join(sorted(p for p in parts[k] if p and is_ljm(p))))
    bs.to_csv(RES / "step4_both_sides.csv", index=False)
    print(f"Both sides: {len(both_keys):,} threads, {len(bs):,} emails "
          f"({len(control)} control people, {len(ljm)} LJM-linked people + @ljminvestments.com)")

    pd.DataFrame([
        {"step": "4a", "what": "People in the email graph (merged addresses)", "emails_in": len(d), "emails_out": g.number_of_nodes()},
        {"step": "4b", "what": f"Region: Louvain communities holding {int(SEED_SHARE*100)}%+ of seeds (people)", "emails_in": g.number_of_nodes(), "emails_out": len(region)},
        {"step": "4c", "what": f"Cohort: seeds + top {TOP_PCT}% betweenness with {MIN_SEED_CONTACTS}+ seed contacts (people)", "emails_in": len(region), "emails_out": len(cohort)},
        {"step": "4d", "what": "Clean emails sent to or from the cohort (ranking bonus, nothing removed)", "emails_in": len(d), "emails_out": sum(touches)},
        {"step": "4e", "what": "Emails in 'both sides' threads (ranking bonus, nothing removed)", "emails_in": len(d), "emails_out": len(bs)},
    ]).to_csv(RES / "funnel_step4.csv", index=False)

    import json
    json.dump({"people": g.number_of_nodes(), "pairs": g.number_of_edges(), "communities": len(comms),
               "seeds": len(seeds), "region_communities": [{"size": len(comms[c]), "seeds": per[c]} for c in keep],
               "region_people": len(region), "cohort": len(cohort), "cohort_seeds": len(S),
               "top_pct_people": len(top), "top_pct_with_seed_contacts": len(picked), "system_removed": len(removed), "emails_touching_cohort": int(sum(touches)),
               "both_sides_threads": len(both_keys), "both_sides_emails": len(bs),
               "control_people": len(control), "ljm_people": len(ljm)},
              open(RES / "step4_stats.json", "w"), indent=1)
    chart(g, co, S, control, is_ljm, people)


def chart(g, co, S, control, is_ljm, people):
    """Cohort network for the paper: the connected core (ties of 5+ emails) and the seeds outside it."""
    from adjustText import adjust_text
    from matplotlib.lines import Line2D
    nodes = set(co["person"])
    sub = nx.Graph((a, b, x) for a, b, x in g.subgraph(nodes).edges(data=True) if x["weight"] >= 5)
    core = sub.subgraph(max(nx.connected_components(sub), key=len)).copy()
    pos = nx.kamada_kawai_layout(core)
    bcmap = dict(zip(co["person"], co["betweenness"]))
    name = people.set_index("email")["name"].to_dict()
    def color(n):
        return ORANGE if is_ljm(n) else BLUE if n in control else GRAY
    fig = plt.figure(figsize=(11, 8), dpi=200, facecolor="#fcfcfb")
    ax = fig.add_axes([0.0, 0.0, 0.74, 0.93]); ax.set_facecolor("#fcfcfb")
    nx.draw_networkx_edges(core, pos, ax=ax, edge_color="#dcdad3", width=0.45)
    order = sorted(core.nodes, key=lambda n: (n in S, color(n) != GRAY))
    sizes = [max(18, min(380, 18 + 2200 * bcmap.get(n, 0) ** 0.5)) for n in order]
    nx.draw_networkx_nodes(core, pos, nodelist=order, ax=ax, node_size=sizes,
                           node_color=[color(n) for n in order], edgecolors="#fcfcfb", linewidths=1.0)
    texts = [ax.text(*pos[n], name.get(n, n).split()[-1], fontsize=7.5, color=INK)
             for n in core if n in S and (n in control or is_ljm(n))]
    adjust_text(texts, ax=ax, expand=(1.3, 1.6), arrowprops=dict(arrowstyle="-", color=INK2, lw=0.4))
    ax.axis("off")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", markersize=8, markerfacecolor=c, markeredgecolor="#fcfcfb", label=t)
                       for c, t in [(BLUE, "Enron control person (accounting, risk, legal, treasury)"),
                                    (ORANGE, "LJM-linked person (LJM or both sides)"),
                                    (GRAY, "Other cohort member")]],
              loc="lower left", frameon=False, fontsize=8, labelcolor=INK2)
    fig.text(0.01, 0.965, f"SPE cohort network: {len(co)} people around 35 seed names", fontsize=11, color=INK)
    fig.text(0.01, 0.94, f"Connected core of {core.number_of_nodes()} people with ties of 5+ emails. Dot size = betweenness "
             "(how often a person sits on the shortest path between others).", fontsize=8, color=INK2)
    outside = sorted((n for n in S if n not in core), key=lambda n: (not is_ljm(n), name.get(n, n)))
    side = fig.add_axes([0.75, 0.08, 0.24, 0.84]); side.axis("off")
    side.text(0, 1, "Seeds outside the core\n(no tie of 5+ emails to it)", fontsize=8.5, color=INK, va="top")
    for i, n in enumerate(outside):
        y = 0.9 - i * 0.045
        side.scatter([0.02], [y], s=30, color=color(n), edgecolors="#fcfcfb")
        side.text(0.07, y, f"{name.get(n, n)}  ({contacts_total(g, n)} email{'s' if contacts_total(g, n) != 1 else ''})", fontsize=7.5, color=INK2, va="center")
    side.set_xlim(0, 1); side.set_ylim(0, 1)
    fig.savefig(RES / "step4_network.png", facecolor=fig.get_facecolor())
    print("Chart: results/step4_network.png")


def contacts_total(g, n):
    return int(sum(x["weight"] for x in g[n].values()))


if __name__ == "__main__":
    main()
