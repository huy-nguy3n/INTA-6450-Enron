# INTA 6450 Enron Project (Part 2)

Group: Duc Huy Nguyen, Sajeera Siao-Pao, Andrew Naidenov, Nathan Haag

Goal: find 5-8 emails showing SPE abuse (LJM / Raptors), logging the email count after every step.

## Start here
| File | What it is |
|---|---|
| `PROGRESS.md` | Steps 0-10, who owns each, checklists, funnel log. Tick boxes as you finish. Source of truth if it disagrees with the PDF. |
| `docs/ASSIGNMENT.md` | Part 2 instructions, data access, rubric |
| `docs/PLAN.md` | Definition, signs of wrongdoing, funnel |
| `docs/SIGN_DESCRIPTIONS.md` | The 9 signs, written for the embedding search |
| `docs/SOURCES.md` | Sources to cite and what each is for |
| `docs/Enron_Part2_Group_Plan.pdf` | Printable plan, one page per person (original split; step 2 has since moved to Duc Huy) |
| `scripts/` | Code, numbered in run order |
| `results/` | Outputs: step 0 feasibility report, step 2 funnel counts and spot-check files |
| `lists/` | Deal, people, term and alias lists (step 3) that the scripts read |
| `notebooks/` | Put the course starter notebook here (download from Canvas) |

## Setup (once)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

The course server (`http://18.188.56.207:9200`) runs Elasticsearch 7.16.2, so the
Python client must be 7.x (pinned in `requirements.txt`).

## Step 0: feasibility search

```bash
python scripts/01_feasibility_search.py            # auto-picks the email index
python scripts/01_feasibility_search.py INDEXNAME  # or name it yourself
```

Writes `results/feasibility_report.md` (hit counts, field list, 10 samples per term)
and `results/feasibility_counts.csv`. Post both in Teams.

## Step 2: export and clean the emails

```bash
pip install -r requirements.txt               # adds pyarrow and tqdm
python scripts/02_export_emails.py            # once, about 10-30 min -> data/raw/emails_raw.parquet
python scripts/03_clean_emails.py             # a few minutes -> data/clean/emails_clean/part-*.parquet
```

`03_clean_emails.py` prints the email count after every rule and writes:
- `results/funnel_step2.csv`: counts for the funnel log
- `results/step2_dropped_sample.csv`: 100 dropped emails; fill in `relevant_yes_no` to confirm nothing important was lost
- `results/step2_alias_review.csv`: address variants that may be one person; add confirmed ones to `lists/aliases.csv` (columns `alias,canonical`) and rerun

The clean file has one row per unique email with: `id`, `mailbox`, `mailboxes` (every mailbox it appeared in),
`copies`, `date` (UTC), `sender`, `sender_person`, `recipients`, `cc`, `bcc`, `recipient_persons`, `n_recipients`,
`subject`, `thread_subject` (RE:/FW: removed), `body` (full text, forwards included), `body_new` (only what the
sender wrote), `is_forward_only`.

**The clean data is in the repo**, so you don't need the server. After pulling, load it with:

```python
import pandas as pd
df = pd.read_parquet("data/clean/emails_clean")   # all 206,607 emails, read from 9 parts
```

It's split into parts under 50 MB because GitHub rejects files over 100 MB. The raw export (`data/raw/`) stays out of git.
Only rerun and commit the cleaner when the group agrees to change the data: every committed version stays in git
history (about 185 MB each time).

## Full data

The emails can also be downloaded as zipped JSON:
https://s3.amazonaws.com/inta.gatech/inta6450-emails.zip
Put it in `data/` (ignored by git, too large to commit).
