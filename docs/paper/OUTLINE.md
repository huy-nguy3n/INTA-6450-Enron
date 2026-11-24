# Paper outline (Part 2)

Due Mon Dec 7, 8:59 pm PST (submit by noon). 10-30 pages including appendixes and emails. MLA citations
(Andrew's section already uses MLA). All four names and the group number on page 1; group number in the file name.
Each writer drafts their own section in `docs/paper/`; Duc Huy merges (step 10).

The rubric scores six things at 5 points each: mechanics, completeness/synthesis, wrongdoing defined,
process/methodology, email content, email analysis. The last two are a third of the grade.

| # | Section (required by the assignment) | Owner | Status | Length | Facts come from |
|---|---|---|---|---|---|
| 1 | Definition of wrongdoing (the reference point for everything after) | Duc Huy | to write | 1 p | `docs/PLAN.md`, Part 1 proposals |
| 2 | Strategy overview: the funnel from 517,401 emails to 5, one paragraph per step | Duc Huy | to write | 1-2 p | table below |
| 3 | Data and cleaning (step 2) | Duc Huy | to write | 1-1.5 p | `PROGRESS.md` step 2, `results/funnel_step2.csv`, `results/step2_dropped_sample.csv` |
| 4 | Lists and external sources (step 3) | Nathan | to write | 1 p | `lists/`, `results/step3_*`, `docs/SOURCES.md` |
| 5 | Network method and chart (step 4) | Duc Huy | to write | 1-2 p | `docs/paper/network_notes.md`, `results/step4_network.png` |
| 6 | Text search and scoring (steps 5-6) | Andrew | drafted | 3 p | `docs/paper/text_search_and_scoring.md` |
| 7 | Validation and selection (steps 7-8) | Duc Huy | to write | 1.5-2 p | `scripts/07_validation.py` docstring, `results/step7_sweep.csv`, `docs/SELECTION_CRITERIA.md`, `results/step8_selection.csv` |
| 8 | The final emails and the analysis of each | Duc Huy | to write | 4-6 p | `docs/paper/final_emails_evidence.md` |
| 9 | Was the set good? What would we fix? What can't be fixed? | Each writes 1 paragraph on their step; Duc Huy merges | to write | 1.5-2 p | bottom of `final_emails_evidence.md` |
| 10 | Works Cited and AI-use disclosure | Duc Huy | to write | 1 p | `docs/SOURCES.md`; each section's AI note |
| A | Appendix: full text of the 5 final emails | Duc Huy | ready | 4-5 p | `results/final_emails/` |
| B | Appendix (optional): funnel table, sweep table, selection table | Duc Huy | ready | 2-3 p | `results/` CSVs |

## Section 8 checklist (Email content + Email analysis, 10 points)

For each email: who, when, which mailbox; a short summary that says only what the email says; the key quote;
which signs are visible; how it meets part (1) and part (2) of the definition; the evidence **against**; the Powers
Report page that corroborates it. Analyze each email on its own (the rubric penalizes summarizing five as one).

## Funnel (real counts)

| Step | What it did | Emails in | Emails out |
|---|---|---|---|
| 2a | Exported from the course Elasticsearch server | - | 517,401 |
| 2b | Remove duplicate copies (same email in several folders) | 517,401 | 254,359 |
| 2c | Drop missing or corrupted dates | 254,359 | 253,877 |
| 2d | Remove near-duplicates (time zone shifts) | 253,877 | 246,050 |
| 2e | Drop mass emails, company-wide lists, newsletters (SPE deal emails always kept) | 246,050 | 233,331 |
| 2f | Keep June 1999 - Dec 2001 | 233,331 | 206,607 |
| 4 | Network: cohort of 362 people; 66,334 emails involve them (ranking bonus, nothing removed) | 206,607 | 206,607 |
| 5a | Name an SPE vehicle or deal | 206,607 | 737 |
| 5b | Drop false deal-name matches | 737 | 694 |
| 5c | Drop after-the-fact news, articles, legal-hold notices | 694 | 548 |
| 6b | Set aside emails on or after Oct 16, 2001 | 548 | 448 |
| 7b | Two or more signs (avoidance = half); tuned to 1.5 on 5 Powers Report events | 448 | 51 |
| 7c | Grouped into threads for reading | 51 | 34 threads |
| 8 | Read against written criteria; final emails | 34 threads | 5 |

Step 4 removes nothing: it adds +0.5 to an email's ranking score if it involves the cohort and +0.5 if it is in a "both sides" thread.
