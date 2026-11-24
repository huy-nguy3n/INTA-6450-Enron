# Reviewer 2: check the final emails (about 45 minutes)

The paper says two people agreed on the final emails, so a second person has to actually check them.
**Suggested reviewer: Nathan.** Please finish by **Thu Dec 3** (the step 8 deadline).

## What to read
1. `docs/SELECTION_CRITERIA.md`: the rules (C1-C4) written before anyone read the threads. 5 minutes.
2. The 5 picks, in `results/final_emails/` (or the trimmed versions in `docs/paper/appendix_A_emails.md`).
   For each, ask: does it meet C1-C4 *from what the email itself says*? `docs/paper/final_emails_evidence.md`
   has reviewer 1's reasoning, but read the email first and decide before reading the notes. 25 minutes.
3. The 9 rows marked "considered, not selected" in `results/step8_selection.csv`. For each, ask: should this
   have been picked over one of the 5? Open the email if the reason doesn't convince you. 15 minutes.
   (The 20 "rejected" rows are optional; they are logistics, paperwork or not about an SPE deal.)

## How to record it
In `results/step8_selection.csv`, for every row you checked:
- `reviewer_2_agrees`: `yes` or `no`
- `reviewer_2_note`: one line, required when you write `no` (which criterion and why)

Then commit with a message like "Step 8: reviewer 2 check" and post in Teams.

## If you disagree
Message Duc Huy. Talk it through and record the outcome in `reviewer_2_note` ("agreed after discussion: ...").
If a pick is dropped or swapped, rerun `python scripts/09_paper_materials.py` after updating the files so the
numbers and appendix stay correct. The paper reports the real result (for example "agreed on 5 of 5" or
"agreed on 4; one replaced after discussion"); it should not claim agreement that didn't happen.
