# Group Plan: SPE Abuse (LJM / Raptors)

Who does what and in what order: see `../PROGRESS.md`. Printable version: `Enron_Part2_Group_Plan.pdf`.

## Definition of wrongdoing
An email counts only if **(1)** it is about a specific SPE transaction (LJM1, LJM2, the Raptors such as
Talon, Timberwolf, Porcupine, Bobcat, or Chewco and Rhythms), and **(2)** it shows the goal was the
accounting result (keeping debt or losses off the books, or booking earnings) rather than moving real
economic risk to an outside party. An Enron insider on both sides of the deal is a strong sign.

**Out of scope:** legitimate hedging and ordinary SPE financing, the California trading schemes,
broadband valuation disputes, and news stories or legal reviews that only mention the deals after the fact.

## Why SPE (step 0 result)
Test searches on the course server (see `../results/feasibility_report.md`):
SPE terms return real deal emails (LJM 821 hits, Raptor 773, LJM2 286, Chewco 195, Talon 99), including
Raptor position reports showing negative credit capacity and lawyers questioning swap transfers between
Raptor vehicles. The backup topic failed: "Death Star" has 7 hits, all a cafeteria newsletter.

## What the data looks like (step 2)
- 517,401 emails -> 206,607 after cleaning (see the funnel log in `../PROGRESS.md`).
- The SPE principals (Fastow, Glisan, Kopper, Causey, McMahon) have no mailbox of their own. Their emails survive only
  in other people's mailboxes, mainly Rick Buy (Chief Risk Officer, an approver of LJM deals), Lay, Skilling, Whalley,
  Kaminski (research, valued the Raptors) and Sara Shackleton (legal). The network step must work from these.

## Signs of wrongdoing
| Sign | What it looks like in email | Business as usual look-alike |
|---|---|---|
| Quarter-end timing | Deal pushed to close near quarter-end, tied to earnings | Routine quarter-close accounting |
| Hedge with own stock | Raptor value depends on Enron's share price; "credit capacity" | Normal hedging with outside parties |
| Insider on both sides | Same people tied to Enron and to LJM (Fastow, Kopper) | Ordinary approval chains |
| Side assurances | Counterparty protected against loss, buy-back promises | Standard contract protections |
| Equity loans / guarantees | Outside "3%" equity funded or guaranteed by Enron | Real third-party equity |
| Capacity patching | Moving swaps or adding value to prop up a Raptor | Normal portfolio rebalancing |
| Windfall to insiders | Unwinds or deals that pay the SPE or insiders unusually well | Fair-value settlements |
| Overridden controls | Accountants, lawyers or risk staff object, deal goes ahead anyway | Normal review back-and-forth |
| Avoidance | "call me", "don't put this in email" (weak alone, half a sign) | Everyday phrasing |

## Funnel
1. Clean: export, remove duplicates (the same email sits in several folders), strip quoted replies, drop mass emails, merge aliases, keep June 1999 - Dec 2001.
2. People: network graph, seeds from the Powers Report, Louvain communities, betweenness, top 15% plus seeds = cohort; flag "both sides" threads.
3. Text: keyword ranking (BM25) on deal names and terms; embeddings scored against the sign descriptions; a sign counts when an email is in the top 5% for it.
4. Combine: SPE mention plus at least 2 other signs, bonus for cohort or "both sides".
5. Validate: known suspicious threads (Powers Report dates) should rank high, routine ones low; tune thresholds.
6. Select: two reviewers read the top threads and agree on 5-8 emails using criteria written in advance.

Log the email count after every step in the funnel log in `../PROGRESS.md`.
