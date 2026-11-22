# Step 6 review notes (sign scoring)

Andrew, Nov 22, 2026. Prepared with help from Claude (AI); see the AI disclosure in the paper.
Script: `scripts/06_sign_scoring.py`. Counts: `results/funnel_step6.csv`.

## How it works, in short

Each of the 548 step 5 candidates is split into passages of about 120 words. The model
(Sentence-Transformers all-mpnet-base-v2) turns each passage and each of the 9 sign descriptions
(`lists/sign_descriptions.csv`) into numbers that capture meaning, and an email's score for a sign is
its best-matching passage. A sign counts as present when the email is in the top 5% for that sign;
an email passes with 2 or more signs (avoidance counts as half).

## Judgment calls

1. **After-the-fact cut-off (Oct 16, 2001).** The first run, with all dates, put 29 of its 52 passing
   emails after Oct 16, 2001: all-employee meeting notices, SEC-inquiry memos, analyst-call notes and a
   forwarded article. They summarize the LJM story, so they match every sign, but the definition excludes
   after-the-fact discussion. Oct 16, 2001 is the day Enron announced its $1.01 billion third-quarter
   charge and the $1.2 billion equity reduction tied to LJM2 entities (Herdman SEC testimony, in
   `docs/SOURCES.md`). Those 100 emails are still scored; the 43 that would pass are listed in
   `results/step6_after_disclosure.csv` in case a reviewer wants to check one.
2. **Two more false deal-name matches** surfaced here and were fixed in step 5: "Raptor Center" (a bird
   sanctuary) and "Pronghorn I/C" (a pipeline building). See `results/step5_review_notes.md`.
3. **Thresholds are relative.** By construction each sign is present in exactly 23 of the 448 in-scope
   emails (top 5%). The cut-offs are in `results/step6_thresholds.csv`.

## Result

45 emails pass, in 32 threads (`results/step6_top_threads.csv`; each email's matching passage for each
sign is in `results/step6_passing_emails.csv`). The subjects of all 32 threads were read; the email
contents have not been reviewed yet (that is steps 7-8). The top threads include Fastow's
"Private Equity Transactions and LJM2" (Aug 2001), "Talon" (Apr 2000), the Raptor restructuring
(Mar 2001), "Raptor 2 hedge", Kaminski's "LJM/Raptor valuations" (Oct 2001) and the Raptor I private
hedge candidates (Sep 2000).

## Caveats for step 7 (validation) and step 8 (selection)

- **A high score means the email talks about these ideas, not that it proves wrongdoing.** Some
  high-ranked threads look like routine legal paperwork, for example Kay Mann's late-2000 emails about
  who signs for LJM on turbine and other agreements ("THE agreement", the SWPC letter agreement, "Enron Issues
  Letter"). Signs S3 (insider on both sides) and S4 (side assurances) tend to fire together on contract
  language. Step 8's checklist should catch these.
- **32 threads, not 50.** The plan asked for the top 50. To get more, step 7 can loosen the rule,
  for example `MIN_SIGNS = 1.5` or `TOP_PCT = 7` at the top of the script (rerun takes about 20 seconds).
- **Step 4 bonus not applied yet.** The cohort and "both sides" bonuses are coded but wait for
  `results/step4_cohort.csv` (column `person`) and `results/step4_both_sides.csv` (column `id`).
- **Keep validation honest.** Per `docs/SIGN_DESCRIPTIONS.md`, don't rewrite sign descriptions using wording
  from the validation threads, or the check becomes circular.
