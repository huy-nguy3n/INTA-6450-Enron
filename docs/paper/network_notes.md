# Network method (step 4): notes for the paper

Step 4 was done by Duc Huy on Nov 24 with help from Claude (AI); include in the
AI disclosure. Script: `scripts/04_network_cohort.py`. Chart: `results/step4_network.png`.

## What was done
- **Graph:** 40,412 people (merged addresses), 135,913 pairs who emailed each other, edge weight = number of
  emails, from the 206,607 clean emails.
- **Seeds:** the 35 people in `lists/people.csv` with an address (Nathan's step 3 list). All 35 are in the graph.
- **Louvain** (Blondel et al. 2008), seed 42: 920 communities. The seeds split into two large ones:
  leadership/finance/risk/legal (4,029 people, 14 seeds: Fastow, Glisan, Causey, Buy, Skilling, McMahon, Watkins)
  and the Raptor working group (3,693 people, 12 seeds: Shackleton, Cook, Siurek, McKillop, LJM Investments staff).
- **Betweenness** (Freeman 1977) inside those two (7,722 people), distance = 1 / emails, sampled from 1,000 sources.
- **Cohort:** 35 seeds + 327 people in the top 15% for betweenness who emailed 2+ seeds = **362 people**;
  3 system addresses removed (`results/step4_cohort_removed.csv`). 66,334 clean emails involve the cohort.
- **"Both sides" threads:** 194 threads, 355 emails, with an Enron control person (17 people: accounting, risk,
  legal, treasury, approvals, audit) and an LJM-linked person (9 people + any @ljminvestments.com address).
- **Use:** +0.5 ranking bonus each (steps 6-7). Nothing is removed.

## Changes from the Part 1 plan (say why in the paper)
1. Two communities instead of one: one would have dropped either the approvers or the Raptor working group.
2. Top 15% by rank, not by value: most people have betweenness 0, so a value cut kept almost everyone.
3. Added "emailed 2+ seeds": otherwise central but unrelated hubs (IT, HR, trading floor) enter the cohort.
4. Fixed Python's hash seed so Louvain gives the same answer every run.

## Results
- **Validation:** with the bonus, the median known-suspicious email ranks 158th of 448 (217th without it); routine
  emails stay low (383rd), false deal-name matches sink to about 420th. Every known-suspicious email involves the
  cohort; 67% of routine logistics emails do; 17% of false matches do.
- **Final emails:** all five involve cohort members; #4 (Fastow to Skilling) is also in a "both sides" thread.
- **Most central non-seeds:** Louise Kitchen (head of EnronOnline/ENA), Mark Taylor and Tana Jones (ENA legal), John
  Lavorato, Sally Beck (operations), David Delainey (ENA CEO). They connect the deal teams to everyone else.
- **What the chart shows:** Enron's control people (Causey, Buy, Port, Derrick, Rogers, Shackleton, Cook) sit in the
  middle of the network. Fastow and Glisan sit at its edge, and most LJM staff (Kopper, Hinds, Flores, Roman, Lynn,
  Yaeger Patel) have no tie of 5+ emails at all (1-10 emails each).
- **Example "both sides" thread:** the Dec 18, 2000 Raptor position report went to Buy, Causey, Port, Mintz,
  Colwell, Faldyn and Siurek *and* to Fastow, Kopper, Glisan, Yaeger and amy.flores@ljminvestments.com.

## Limitations
- The SPE principals have no mailboxes, so the network sees them only through others' inboxes (the weak ties above
  are partly a collection artifact, not proof they avoided email).
- "Both sides" over-flags Kristina Mordaunt: listed as LJM-linked for her Southampton Place investment, but most
  flagged threads are her ordinary legal work on Enron Broadband deals.
- Threads are approximated by subject + calendar quarter; generic subjects can merge unrelated emails.
- The cohort is large (362) and touches 84% of in-scope candidates, so its bonus separates false matches well but
  separates real deals from routine deal logistics less.
