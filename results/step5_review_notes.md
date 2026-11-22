# Step 5 review notes (keyword ranking)

Andrew, Nov 22, 2026. Prepared with help from Claude (AI); see the AI disclosure in the paper.
Script: `scripts/05_keyword_ranking.py`. Counts: `results/funnel_step5.csv`.

## 1. Deal-name check (20 random hits outside the core LJM/Raptor/Chewco set)

Step 3 found 737 emails naming a deal. 144 of them name only JEDI or Rhythms, so those two names
were checked by reading 20 random hits each.

- **JEDI (99 emails name only JEDI): kept.** Most hits are real JEDI / JEDI II partnership business
  (asset sales, cash schedules, CalPERS). One was a Star Wars movie listing and a few were news;
  the news is removed by the after-the-fact rule below. JEDI is on the team's deal list (Chewco / JEDI).
- **Rhythms (45 emails name only Rhythms): mostly noise.** 15 of 20 were unrelated: `@rhythms.net`
  addresses, "circadian rhythms", music, telecom newsletters, and Enron's restricted-stock list.
  Rule: an email that names no other deal counts only when it says "Rhythms stock", "Rhythms sale",
  "Rhythms hedge" and similar (Enron's Rhythms shares, which LJM1 hedged). This removed 34 emails and
  kept Sara Shackleton's March 2000 emails about selling the Rhythms stock.
- **Two more false matches, found while reviewing step 6:** "Raptor Center" (a bird sanctuary, in an
  email arranging lunch) and "Pronghorn I/C" (an EOG pipeline interconnect building, not the Raptor company
  Pronghorn I). Both phrases are blanked out before deal matching. Together with Rhythms, 43 emails dropped.
  Note for step 3 (Nathan): the cleaner and `04_list_counts.py` may want the same rule.

## 2. After-the-fact emails (out of scope by the definition)

146 emails were dropped as news, press or legal notices. All 146 subjects were read; each was a news
digest ("Enron Mentions", VentureWire), a forwarded article or analyst note, an Oct 2001 press
statement, or one of the Oct-Nov 2001 document-preservation notices that list every LJM deal by name.
The full list with the reason for each is in `results/step5_after_the_fact.csv`.
A few forwarded articles may still be in the candidates (for example "Business Week: The Enron
Debacle"); step 8's checklist removes any that reach the final review.

## 3. Search terms (20 random hits per term)

Up to 20 random hits per term were read inside the remaining candidates (`results/step5_term_samples.csv`).
10 terms were dropped because most hits used the word in an unrelated sense; each is listed with its
reason in `lists/step5_dropped_terms.txt`. The biggest offenders were "guarantee" (mostly "I cannot
guarantee the quality of the final product") and "loan" (file-room notices and project loans).
Borderline terms that were kept: "hedging" and "Andersen" (about half on-topic), "share price"
(2 of 4), and "year-end" was dropped at 3 of 13 on-topic.

## 4. Result

548 candidate emails, ranked by BM25 (`results/step5_candidates.parquet`; readable top 100 in
`results/step5_candidates_top100.csv`). All 548 go to step 6; 201 of them contain at least one kept
search term. The top of the list is dominated by Raptor hedge and restructuring threads
(TNPC warrants, Raptor restructuring, Raptor position reports, Kaminski's Raptor valuation emails),
which is what the definition targets. A high BM25 score only means the email uses many rare
SPE-related terms; it is not evidence of wrongdoing by itself. Steps 6-8 decide that.
