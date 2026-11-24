# Progress Tracker

**Due: Monday, Dec 7, 2026, 8:59 pm PST.** Target submit: Dec 7 by noon (buffer).

Last updated: Tue Nov 24 (steps 0-8 done; step 8 needs reviewer 2).

This file is the source of truth. If it disagrees with the PDF plan (for example, step 2 moved from Nathan to Duc Huy), follow this file.
Step numbers here (0-10) are the group's steps. The numbered lists on each person's page of the PDF plan are separate.

Tick a box when it's done (edit this file on GitHub, or ask in Teams).
Status: ⬜ not started · 🟨 in progress · ✅ done

| Step | Task | Owner | Needs | Deadline | Status |
|---|---|---|---|---|---|
| 0 | Test searches and topic decision | Duc Huy, all agree | - | Wed Nov 18 | ✅ |
| 1 | Shared setup (repo, Teams, funnel log) | Duc Huy | 0 | Wed Nov 18 | ✅ |
| 2 | Export and clean the emails | Duc Huy | 1 | Fri Nov 20 | ✅ |
| 3 | Deal, people and term lists | Nathan | 1 | Fri Nov 20 | ✅ |
| 4 | Network: find the SPE cohort | Duc Huy | 2, 3 | Tue Nov 24 | ✅ |
| 5 | Keyword ranking | Andrew | 2, 3 | Tue Nov 24 | ✅ |
| 6 | Sign scoring and combining | Andrew | 4, 5 | Mon Nov 30 | ✅ |
| 7 | Validation and threshold tuning | Duc Huy, Andrew | 6 | Wed Dec 2 | ✅ |
| 8 | Pick the final 5-8 emails | Duc Huy, second reviewer (Nathan?) | 7 | Thu Dec 3 | 🟨 (reviewer 2 to confirm) |
| 9 | Email analysis and paper sections | All | 8 | Sat Dec 5 | 🟨 |
| 10 | Merge, proofread, submit | Duc Huy | 9 | Mon Dec 7, noon | ⬜ |

Thanksgiving is Thu Nov 26, so steps 4-5 are due before it.
Steps 2 and 3 can run at the same time. Steps 4 and 5 can run at the same time.
While waiting, prep the next step: Sajeera and Andrew write code on a sample, Duc Huy builds the validation set.

---

## Step 0: Test searches and topic decision (Duc Huy, all agree)
- [x] Run `scripts/01_feasibility_search.py`
- [x] Result: SPE terms return real deal emails; California "Death Star" returns only a cafeteria newsletter. Go with SPE.
- [x] Post results in Teams (Nov 18 update)
- [x] Definition posted for the group to confirm (Nov 18 update)

> **Definition:** an email counts only if (1) it is about a specific SPE transaction (LJM1, LJM2, the Raptors such as Talon, Timberwolf, Porcupine, Bobcat, or Chewco and Rhythms), and (2) it shows the goal was the accounting result (keeping debt or losses off the books, or booking earnings) rather than moving real economic risk to an outside party. An Enron insider on both sides of the deal is a strong sign.

## Step 1: Shared setup (Duc Huy)
- [x] Commit the repo (scripts, docs, tracker, results; `data/` stays out of git)
- [x] Push to GitHub (repo is private)
- [x] Add Sajeera, Andrew, Nathan as GitHub collaborators
- [x] Clean data committed to the repo as parts in `data/clean/emails_clean/` (no server or Teams download needed)
- [x] Repo link and setup steps (`README.md`) sent to everyone
- [x] Due date and step deadlines posted in Teams

## Step 2: Export and clean the emails (Duc Huy)
Run `scripts/02_export_emails.py`, then `scripts/03_clean_emails.py` (see README).
- [x] Export all emails (from the server or the zip) into one table: id, mailbox, date, sender, recipients, cc, subject, body
- [x] Remove duplicates (same email appears in several folders), plus near-duplicates from time zone shifts
- [x] Strip quoted replies (`body_new`; full `body` kept for forwarded evidence)
- [x] Drop bad dates, mass emails (more than 25 recipients), newsletters; emails naming an SPE deal are always kept
- [x] Spot-check: 0 of 100 randomly sampled dropped emails were SPE-related (`results/step2_dropped_sample.csv`; 7 used words like "hedge" or "equity" in a trading or utility sense, noted in the file)
- [x] Merge middle-initial address variants automatically
- [x] Aliases for the key SPE people confirmed in `lists/aliases.csv` (Skilling, Lay, McMahon, Kaminski, Shackleton, Schuler, Derrick, Whalley, Gibner, Port); 182 address variants merged in total (203 after Nathan's step 3 additions, see step 3)
- [x] Keep June 1999 - Dec 2001 (2002 SPE emails saved in `results/step2_spe_after_window.csv`)
- [x] Log every count in the funnel log below
- [x] Run on the real data: 517,401 -> 206,607 clean emails (529 name an LJM, Raptor, Talon or Chewco deal)
- [x] Finding for steps 3-4: Fastow, Glisan, Kopper, Causey and McMahon have **no mailbox** in the corpus. Their emails appear only in others' mailboxes, mainly `buy-r` (Rick Buy, Chief Risk Officer), `lay-k`, `skilling-j`, `whalley-g`/`whalley-l`, `kaminski-v` and `shackleton-s`.
- **Done when:** clean data is in the repo and counts are logged

## Step 3: Deal, people and term lists (Nathan)
Save these exact file names, since the scripts read them:
- [x] `lists/deals.txt`: deal and vehicle names from the Powers Report, one per line (check spellings). The cleaner already uses LJM, LJM1, LJM2, Raptor, Talon, Timberwolf, Porcupine, Bobcat, Chewco, Rhythms, JEDI; add any others.
- [x] `lists/people.csv`: columns `name,email,role,side` (side = Enron, LJM, or both); note who has their own mailbox in the corpus (`mailbox` column in the clean data)
- [x] `lists/terms.txt`: one term per line (credit capacity, equity loan, guarantee, restructure, quarter-end, 3 percent, ...)
- [x] Aliases for the main SPE people are already in `lists/aliases.csv`; add pairs only for anyone else in `people.csv` (see `results/step2_alias_review.csv`)
- [x] After adding deals or aliases, rerun `python scripts/03_clean_emails.py` and update the funnel log
- [x] Lists drafted Nov 21 (Nathan): `deals.txt` 22 names, `people.csv` 36 people (+ `mailbox` column), `terms.txt` 66 terms. Counts: `python scripts/04_list_counts.py` -> `results/step3_list_counts.csv` (about 6 s); rejected names and terms with their counts are in `deals.txt` comments and `results/step3_term_counts.csv`
- [x] **Alias decision (Nathan, Nov 21):** added 22 pairs to `lists/aliases.csv`: `klay@enron.com` -> Kenneth Lay (311 emails, 300 in `lay-k`); `lance.schuler-legal@` and `schuler.lance-legal@` -> Lance Schuler; Fastow (`andrew.fastow@ljminvestments.com`, `andrew.s.fastow@`, `s..fastow@`, `andy.fastow@`); Causey (`rcausey@`); Buy (`rbuy@`, `rbuy@ect.enron.com`, `richard.buy@`); McMahon (`jmcmahon@`, `jeffery.mcmahon@`); Gibner (`sgibner@`, `sgibner@ect.enron.com`, `stinson_gibner@`); `kevin.howard@enron.net`; `ssefton@enron.co.uk`; `lmellencamp@`; `mintz.jordan@`; `gwhalley@`; `jim.derrick@`. **Deliberately not merged:** `vkaminski@aol.com` (Kaminski's personal account, 2,236 address occurrences; a personal account, and merging it would change his counts and network weight a lot). Takes effect only after the cleaner rerun.
- [x] **"Raptors" moved from `deals.txt` to `terms.txt` (Nov 21):** as a deal name it matches the Toronto Raptors and made the cleaner keep 9 fantasy-basketball newsletters (Commissioner.COM E-Reports). Of the 17 emails only "Raptors" catches, 11 are sports and 6 are Kaminski's Feb-Mar 2001 Raptor valuation emails; those 6 stay in the data (not mass emails) and the term search finds them.
- [x] **Rerun Nov 21 (Nathan's machine):** raw re-exported from the course server (517,401, same as before). With the old lists the cleaner reproduces the committed data exactly. With the step 3 lists the funnel is unchanged (517,401 -> 206,607, same email IDs and text); only the person fields change: 203 address variants merged (was 182), 20 senders and the recipients of 483 emails remapped (Lay 1,301 -> 1,607 emails, Lance Schuler 174 -> 315). Deal-name exemption: 34 kept (32 inside the window). Backup of the previous clean data and results: `data/raw/backup_pre_alias/` (git-ignored). `04_list_counts.py`: 737 emails name a deal (734 with the built-in names only).
- [x] **Checked against the Powers Report (Nov 21):** all active deal names appear in it except Grizzly I and Roadrunner I (from the emails). Roles confirmed (Southampton Place partners: Glisan, Mordaunt, Lynn, Yaeger Patel, Hinds; Trushar Patel worked on the later Raptors); only Chris Loehr's title is unconfirmed. Added William Dodson (Kopper's partner, Chewco; no address in the corpus). Correction: Powers ch. VI lists Cuiaba, ENA CLO, Nowa Sarzyna, MEGS, Yosemite and Backbone as LJM deals; they went into `terms.txt` (noisy as deal names), with Big River Funding, Little River Funding and Big Doe (0 real hits).
- **Done when:** lists are committed to the repo and posted in Teams

## Step 4: Network: find the SPE cohort (Duc Huy)
Script: `scripts/04_network_cohort.py` (about 1 minute). Notes for the paper: `docs/paper/network_notes.md`.
- [x] Graph of 40,412 people and 135,913 email pairs from the clean data
- [x] 35 seeds from `lists/people.csv`
- [x] Louvain: the seeds split across two large communities (approvers / Raptor working group), so both are used
- [x] Betweenness inside them; cohort = seeds + top 15% by rank who emailed 2+ seeds = **362 people** (`results/step4_cohort.csv`)
- [x] System addresses removed and listed (`results/step4_cohort_removed.csv`)
- [x] "Both sides" flag: 194 threads, 355 emails (`results/step4_both_sides.csv`)
- [x] Network chart for the paper: `results/step4_network.png`
- [x] Bonuses applied in step 7 (no model rerun needed): median known-suspicious rank 217 -> 158; same 34 review threads
## Step 5: Keyword ranking (Andrew)
Input: `pd.read_parquet("data/clean/emails_clean")` (in the repo). Search `subject` + `body`.
- [x] Rank emails by the term lists with BM25 on the clean file. `scripts/05_keyword_ranking.py` computes BM25 itself (same formula and settings as Elasticsearch: k1 1.2, b 0.75; idf from all 206,607 clean emails) so multi-word terms count as phrases; no new package needed. About 1-2 min.
- [x] Read 20 random hits per word; dropped 10 terms that mostly return noise (reasons in `lists/step5_dropped_terms.txt`)
- [x] Keep emails that name an SPE or deal: 737 (same as step 3). Bare "Rhythms" with no other deal was mostly noise (15 of 20 read), so it now counts only for Enron's Rhythms shares or hedge; "Raptor Center" (bird sanctuary) and "Pronghorn I/C" (pipeline building) were also false matches: 694
- [x] Dropped 146 after-the-fact emails (news digests, forwarded articles, Oct-Nov 2001 document-preservation notices), which the definition excludes; all subjects read, list in `results/step5_after_the_fact.csv`: **548 candidates**
- [x] Notes on every judgment call: `results/step5_review_notes.md`
- **Done when:** candidate set saved, count logged. Saved: `results/step5_candidates.parquet` (548, ranked; input for step 6), readable top 100 in `results/step5_candidates_top100.csv`

## Step 6: Sign scoring and combining (Andrew)
- [x] Write a description of each sign (Andrew, Nov 18) -> `docs/SIGN_DESCRIPTIONS.md`
- [x] Embed emails and sign descriptions; score each email against each sign. `scripts/06_sign_scoring.py`, model all-mpnet-base-v2; each email split into ~120-word passages, score = best passage. Full sign descriptions in `lists/sign_descriptions.csv`. First run ~17 min on an Intel Mac, then cached (`data/cache/`, git-ignored): reruns ~20 s
- [x] Set aside emails from Oct 16, 2001 on (Enron's Q3 charge and LJM2 equity-reduction announcement; source in `docs/SOURCES.md`). In a first run they took 29 of 52 passing spots with all-employee notices, SEC-inquiry memos and analyst calls. Kept for reference in `results/step6_after_disclosure.csv`
- [x] Mark a sign present when an email is in the top 5% for it (cut-offs from in-scope emails: `results/step6_thresholds.csv`)
- [x] Combine: SPE mention plus at least 2 other signs (avoidance = half). Cohort / "both sides" bonus is coded but waits for step 4 files `results/step4_cohort.csv` (column `person`) and `results/step4_both_sides.csv` (column `id`); rerun step 6 after they land (~20 s)
- [x] Notes and caveats for step 7: `results/step6_review_notes.md`
- **Done when:** ranked list of threads saved, count logged. Saved: `results/step6_passing_emails.csv` (45 emails, with the matching passage for each sign) and `results/step6_top_threads.csv` (32 threads)

## Step 7: Validation and threshold tuning (Duc Huy, Andrew)
Script: `scripts/07_validation.py` (pandas only; reuses step 6's saved similarities, runs in seconds).
- [x] Known-suspicious set by fixed rule, written before looking at scores: candidates in 5 Powers Report event windows whose subject names the event (63 emails: Rhythms unwind p. 89, Talon/LJM2 $41M pp. 102-107, Avici back-dating p. 108, credit-capacity shortfall and cross-guarantee pp. 110-121, Q1 2001 restructuring pp. 121-125). Known-routine set: 57 emails (39 logistics, 18 false deal matches), plus 2 re-labeled as substantive after reading. All in `lists/validation_set.csv`
- [x] Reproduced step 6 exactly (45 emails, 32 threads), then swept TOP_PCT 5-10 and MIN_SIGNS 1.5-2.5 (`results/step7_sweep.csv`)
- [x] Chosen by the pre-set rule (most events, then fewest routine emails, then closest to 50 threads): **TOP_PCT = 5, MIN_SIGNS = 1.5** -> 51 emails in 34 threads; all 5 events covered (step 6's setting covered 4); 2 routine emails pass; 0 false matches pass; median rank 217 (suspicious) vs 376 (routine)
- [x] Label check: the 4 "routine" emails that passed were read; 2 were mislabeled by subject and are substantive (they became final emails #4 and #5)
- [x] Finding: the Raptor position reports score low; they state the shortfall but describe no fix (context, not the act). Not fixed by rewording signs, to keep validation honest
- [x] `scripts/06_sign_scoring.py` now uses MIN_SIGNS = 1.5. Step 4 bonuses are applied in `scripts/07_validation.py`, so step 6 does not need to rerun
- **Done when:** suspicious threads rank high, routine ones rank low, review list delivered (`results/step7_top_threads.csv`)

## Step 8: Pick the final 5-8 emails (Duc Huy, second reviewer)
- [x] Selection criteria written before reading: `docs/SELECTION_CRITERIA.md`
- [x] Reviewer 1 (Duc Huy) read all 34 threads: 5 selected, 9 considered but not selected, 20 rejected, each with the failed criterion and reason (`results/step8_selection.csv`)
- [ ] **Reviewer 2 (suggest Nathan): follow `docs/paper/REVIEWER2.md` (about 45 minutes); fill in `reviewer_2_agrees` and `reviewer_2_note`**
- [x] Full text of each final email saved in `results/final_emails/`

| # | Date | Email | Main signs | Powers |
|---|---|---|---|---|
| 1 | Apr 12, 2000 | Talon: PwC analysis sets LJM2's return ($30m / 25-30% IRR) before any hedging | Windfall, own stock | pp. 102-107 |
| 2 | Oct 26, 2000 | Raptor I: lock in Enron's stock value in Talon "by the end of business today" | Own stock, capacity patch, insider | pp. 110-111 |
| 3 | Mar 9-12, 2001 | Raptor restructuring plan: 12M Enron shares to add $294-378M of credit capacity | Capacity patch, own stock, concerns | pp. 121-125 |
| 4 | Apr 16, 2001 | Fastow to Skilling: LJM "put at a disadvantage" as bidder for an Enron business | Insider on both sides, overridden control | (not in Powers) |
| 5 | Aug 23-27, 2001 | After the March "fix-up": "share dilution but no impact on Enron income" | Own stock, capacity patch | pp. 121-128 |
- **Done when:** final emails saved in `results/final_emails/`

## Step 9: Email analysis and paper sections (All)
Paper outline with owners and the full funnel table: `docs/paper/OUTLINE.md`.
- [x] Evidence notes for each final email (exact quotes, signs, for/against, Powers pages): `docs/paper/final_emails_evidence.md`
- [ ] Duc Huy: write the email analysis section from the evidence notes
- [ ] Duc Huy: definition; data and cleaning (moved from Nathan, since Duc Huy did step 2); validation and selection (steps 7-8)
- [ ] Nathan: external sources section (and reviewer 2 for step 8)
- [ ] Duc Huy: strategy overview and network method with the chart (notes in `docs/paper/network_notes.md`)
- [x] Andrew: text search and scoring method (`docs/paper/text_search_and_scoring.md`)
- [ ] Everyone: one paragraph on what to fix next time and what can't be fixed

## Step 10: Merge, proofread, submit (Duc Huy)
- [ ] Merge all sections; add the definition and the funnel table
- [ ] Citations, AI disclosure, all names and group number on page 1
- [ ] Everyone reviews the full draft
- [ ] Submit on Canvas with the group number in the file name

---

## Funnel log (fill in real counts)

| Step | What it did | Emails in | Emails out | Who |
|---|---|---|---|---|
| Start | Full index `enron` | - | 517,401 | Duc Huy |
| 2b | Remove duplicate copies | 517,401 | 254,359 | Duc Huy |
| 2c | Drop missing or corrupted dates | 254,359 | 253,877 | Duc Huy |
| 2d | Remove near-duplicates (time zone shifts) | 253,877 | 246,050 | Duc Huy |
| 2e | Drop mass emails, lists, newsletters (SPE deal emails kept) | 246,050 | 233,331 | Duc Huy |
| 2f | Keep June 1999 - Dec 2001 | 233,331 | 206,607 | Duc Huy |
| 3 | Rerun with step 3 aliases and deal list (Nov 21): funnel unchanged; 203 address variants merged (was 182) | 517,401 | 206,607 | Nathan |
| 4 | Cohort of 362 people; emails involving them (ranking bonus, nothing removed) | 206,607 | 66,334 | Duc Huy |
| 5a | Name an SPE vehicle or deal | 206,607 | 737 | Andrew |
| 5b | Drop false matches (bare "Rhythms", "Raptor Center", "Pronghorn I/C") | 737 | 694 | Andrew |
| 5c | Drop news, forwarded articles, document-preservation notices | 694 | 548 | Andrew |
| 6b | Set aside emails sent on or after Oct 16, 2001 (after-the-fact) | 548 | 448 | Andrew |
| 6c | SPE mention plus 2+ signs (sign = top 5%; avoidance = half) | 448 | 45 | Andrew |
| 6d | Grouped into threads | 45 | 32 | Andrew |
| 7b | Tuned rule: sign = top 5%, pass at 1.5+ signs (validated on 5 Powers events) | 448 | 51 | Duc Huy |
| 7c | Grouped into threads (review list) | 51 | 34 | Duc Huy |
| 8 | Read all 34 threads against written criteria; final emails | 51 | 5 | Duc Huy (+ reviewer 2) |
