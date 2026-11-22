# Data and Cleaning (draft, Nathan, step 9)

> Draft for review. Numbers are from the Nov 21 rerun with the step 3 aliases and deal list (the funnel
> counts did not change; only the merged-person fields did). Text in **[TBD: ...]** still needs checking
> (roles, citations). Citations are APA; the list is at the end.

## 1. Data source and access

We used the Enron email corpus, the collection of internal Enron email released by the Federal Energy
Regulatory Commission during its investigation and later prepared for research use (Klimt & Yang, 2004).
The course provided it as an Elasticsearch 7.16.2 index (`enron`) with 517,401 emails. Each record holds
`sender`, `recipients`, `cc`, `bcc`, `date`, `subject` and `body`, and the record ID starts with the
mailbox (custodian) the email was found in, for example `buy-r` for Rick Buy.

We exported every record from the server to one local table (`scripts/02_export_emails.py`), so that all
later steps run on a fixed copy of the data and can be repeated. The cleaned result is stored in the
group repository as Parquet files (`data/clean/emails_clean/`), so every member works from exactly the
same 206,607 emails.

## 2. Cleaning rules and counts

`scripts/03_clean_emails.py` applies the rules below in order and logs the count after each one
(Table 1). Before the rules run, the script repairs quoted-printable artifacts in the body (such as `=20`
and soft line breaks) and turns the address fields into lists of lowercase addresses.

**Table 1. Cleaning funnel**

| Step | Rule | Emails in | Emails out | Removed |
|---|---|---:|---:|---:|
| 2a | Full export of the `enron` index | - | 517,401 | - |
| 2b | Remove exact duplicate copies | 517,401 | 254,359 | 263,042 |
| 2c | Drop missing or corrupted dates | 254,359 | 253,877 | 482 |
| 2d | Remove near-duplicates (time-zone shifts) | 253,877 | 246,050 | 7,827 |
| 2e | Drop mass emails, company-wide lists and newsletters (SPE emails kept) | 246,050 | 233,331 | 12,719 |
| 2f | Keep June 1999 - December 2001 | 233,331 | 206,607 | 26,724 |

**2b. Exact duplicates.** The same email is often stored several times: in the sender's "sent" folder, in
each recipient's inbox, and in folders such as "all documents" and "discussion threads". Klimt and Yang
(2004) describe the same problem. We treated two records as the same email when sender, timestamp,
subject and body all match (after whitespace and case are normalized). We kept one copy and recorded how
many copies existed and in which mailboxes (`copies`, `mailboxes`), so the information about who held
the email is not lost. More than half the corpus (263,042 records) was duplicate copies.

**2c. Bad dates.** We dropped 482 emails whose date was missing or outside 1998-2002. Those are parsing
errors, not real dates, and they cannot be placed on the deal timeline.

**2d. Near-duplicates.** Some copies of the same email carry timestamps shifted by a few hours (time zones)
or a different form of the sender's address, so exact matching misses them. We treated emails with the
same subject and body (at least 50 characters) sent within 24 hours of each other as one email. This
removed another 7,827.

**2e. Mass emails, lists and newsletters.** Emails sent to more than 25 recipients, to company-wide
distribution lists (such as "all employees" or "everyone" addresses), or from newsletter and announcement
senders (such as "announcements", "newsletter", "noreply" or "mailer" addresses) are broadcasts, not
private discussion of a deal, so we dropped them. Some SPE material was also widely distributed, such as
Raptor position reports, so **any email naming an SPE deal was kept even if it met a drop rule**. This
exemption saved 34 emails, 32 of them inside the investigation window.

**2f. Investigation window.** We kept June 1, 1999 through December 31, 2001. The start is the month the
board approved LJM1 (June 28, 1999; Winokur, 2002). The end is Enron's bankruptcy filing in December 2001.
Later email is mostly litigation, document-preservation notices and press coverage of the collapse,
which our definition puts out of scope. To avoid losing context, the 82 post-window emails that name an
SPE deal were saved separately (`results/step2_spe_after_window.csv`).

**Quoted replies.** Replies and forwards repeat earlier messages, so the same sentence can be counted many
times. For every email we stored both the full `body` (which keeps forwarded evidence) and `body_new`, the
text the sender wrote before the first "Original Message", "Forwarded by", "From: ... Sent:" header or
">" quote marker. 16,287 emails consist only of a forward with no new text.

## 3. Spot-check of dropped emails

To check that cleaning did not remove relevant material, we drew a random sample of 100 emails dropped
under rule 2e (fixed random seed 42) and read each one: 70 were dropped for more than 25 recipients, 24
for a newsletter or announcement sender, and 6 for a company-wide list. **None of the 100 was about an SPE
transaction.** Seven used words from our term list in an unrelated sense, for example "hedge" for trading
books in a value-at-risk report and "equity" for a utility's stock in acquisition news. That is a warning
for the keyword step: these words are common in Enron's ordinary trading business. The labeled sample is
in `results/step2_dropped_sample.csv`.

Rules 2b and 2d remove copies, not unique content. Rules 2c and 2f remove emails by date only. Rule 2e is
the only one that could drop a unique relevant email, which is why we spot-checked it.

## 4. Merging address variants (aliases)

The same person often appears under several addresses, for example `jeff.skilling@enron.com`,
`jeffrey.skilling@enron.com` and `jeff_skilling@enron.com`. The corpus is known for this (Noever, 2020).
For the network step, a person's addresses must be merged, or one person shows up as several weaker
nodes. We merged addresses in two ways:

1. Automatic: `first.m.last@enron.com` was merged into `first.last@enron.com` when the short form exists.
2. Manual: a reviewed list (`lists/aliases.csv`, columns `alias,canonical`) for the key SPE people:
   Skilling, Lay, McMahon, Kaminski, Shackleton, Schuler, Derrick, Whalley, Gibner and Port.

This first pass merged 182 address variants. The cleaned data keeps both the original `sender` and the
merged `sender_person` / `recipient_persons`. When building the step 3 people list we found further
variants for SPE people, so in step 3 we added 22 more pairs, approved by the group: `klay@enron.com` → Kenneth Lay (311 emails,
300 of them in Lay's own mailbox), `lance.schuler-legal@enron.com` → Lance Schuler (the address used
on all of his SPE emails), and smaller variants for Fastow (including his `@ljminvestments.com`
address), Causey, Buy, McMahon, Gibner, Kevin Howard, Sefton, Mellencamp, Mintz, Whalley and Derrick.
We deliberately did not merge `vkaminski@aol.com`, Vince Kaminski's personal account: it appears on
2,236 address lines, and as a personal account it would change his counts and his weight in the
network a lot. After the rerun, 203 address variants are merged in total. The email count did not
change (206,607); only the person fields did: 20 senders and the recipients of 483 emails now point to
the merged person. Lay's email count rose from 1,301 to 1,607 and Lance Schuler's from 174 to 315.
Addresses with fewer than 20 emails are not
flagged by the automatic review, so rare variants for low-volume people (such as Fastow's) had to be
found by searching the address list by name.

## 5. Limitation: the SPE principals have no mailbox

The corpus holds 149 custodians' mailboxes (in the cleaned data), but they were not chosen with the SPEs
in mind. **Andrew Fastow, Ben Glisan, Michael Kopper, Richard Causey and Jeffrey McMahon, the people at
the center of LJM and the Raptors, have no mailbox of their own.** Their email survives only when it was
sent to, or forwarded into, someone else's mailbox. In the cleaned data Fastow appears on 125 emails,
Glisan on 100, Causey on 395, McMahon on 341 and Kopper on only 10. The SPE emails we have come mainly
from Sara Shackleton (legal; about 190 of the roughly 630 emails naming LJM or a Raptor vehicle), Vince
Kaminski (research), Rick Buy (risk; an LJM deal approver), and Lay, Skilling and Whalley.

This has two consequences. First, we see the deals mostly through the eyes of approvers, lawyers and
analysts on the Enron side, not through the LJM side. Conversations among Fastow, Kopper and LJM staff
are almost entirely missing. Only three people with `@ljminvestments.com` addresses appear, each on one
email. Second, the network step (step 4) must find the SPE cohort from these indirect traces, so the
absence of an email from a principal is not evidence that the conversation did not happen.

## 6. Deal, people and term lists (step 3)

Steps 4-6 read three lists from the repository's `lists/` folder. We built them from the Powers Report
(Powers et al., 2002) and from the corpus itself, and checked every entry against the cleaned data.
Names are matched as whole words, ignoring case, in the subject and body.

**Deal names (`lists/deals.txt`).** The list covers the LJM partnerships (LJM, LJM1, LJM2, LJM Cayman,
LJM2 Co-Investment, Swap Sub, Southampton Place), Chewco and JEDI, the Rhythms hedge, and the four Raptor
structures. For each Raptor we listed both the LJM2-side vehicle (Talon, Timberwolf, Porcupine, Bobcat)
and the Enron-side company (Harrier I, Grizzly I, Pronghorn I, Roadrunner I). The Enron-side names came
from the corpus itself (Raptor unwind and dissolution emails), and so did spelling variants used by
Enron staff ("Rythms", "Timberwlf", "Grizzley"). Enron's own November 2001 document-preservation notice,
which lists every transaction counted as an "LJM Deal", was used to check the list. We tested about 80
candidate names. For each we counted the emails naming it and the share of those that also mention LJM,
a Raptor, Chewco, Fastow or Kopper. Names whose hits were mostly unrelated were left out, for example
"Backbone" (193 emails, 6% SPE-related: network backbones), "Cortez" (104, 7%: people's surnames),
"Southampton" (24, 0%: the English port and a Bermuda hotel) and "Cuiaba" (192, 8%: operations of the
Brazilian power plant rather than its sale to LJM1). Enron's other SPEs (Marlin, Osprey, Whitewing)
were also left out because they fall outside our definition. We also left out the plural "Raptors",
even though Kaminski's Raptor valuation emails use it: it matches the Toronto Raptors basketball team,
and in a test run it made the cleaner keep nine fantasy-basketball newsletters. Of the 17 emails that
only "Raptors" catches, 11 are about basketball. The six real ones stay in the data anyway (they are not
mass emails), and "Raptors" is in the term list so the keyword step still finds them. The final list
matches 737 emails, against 734 for the cleaner's built-in list. Two built-in names stay noisy: "Rhythms"
(also a stock on a trading restricted list, and music) and "JEDI" (also Star Wars).

**People (`lists/people.csv`).** 35 people with name, merged email address, role and side (Enron, LJM, or
both), plus whether they have a mailbox in the corpus. Nine are on the LJM side or both sides: Fastow,
Kopper, Glisan and Mordaunt held Enron jobs while investing in or running LJM vehicles; Kathy Lynn and
Anne Yaeger Patel were Enron employees named in November 2001 press as LJM partners; three are LJM
Investments staff. Twenty-six are Enron
approvers, executives, lawyers and accountants who handled the deals, including Andersen's engagement
partner. Seven have their own mailbox (Lay, Skilling, Buy, Kaminski, Whalley, Derrick, Shackleton).
Addresses were taken from the senders and recipients in the cleaned data, not guessed.
Roles were confirmed from the emails themselves (signatures, organization announcements and press
clippings in the corpus). Two (Chris Loehr, Trushar Patel) appear on Raptor paperwork but their titles
are not stated in any email **[TBD: confirm in the Powers Report or drop the role detail]**.

**Terms (`lists/terms.txt`).** 57 terms: "Raptors" (see above) plus 56 taken from the nine signs of wrongdoing (`docs/SIGN_DESCRIPTIONS.md`),
such as "credit capacity", "quarter-end", "3 percent", "equity loan", "guarantee", "restructure",
"mark-to-market", "hedge", "put option" and "total return swap". For each candidate (about 130 tried)
we compared how often it appears in emails naming an SPE deal with how often it appears in the whole
corpus (`results/step3_term_counts.csv`). The most specific were "related party", "writedown", "credit
capacity", "Enron shares", "FAS 125", "off-balance-sheet" and "conflict of interest", each 70 to 180
times more frequent in SPE emails than overall. Phrases for the avoidance sign ("call me", "please call",
"delete this") were dropped: "call me" appears in 8,592 emails and is no more common in SPE emails than
anywhere else, and "delete this" comes mostly from email disclaimers. That sign is left to the
embedding step, which matches meaning rather than exact words.

**Limitations of the lists.** We could not download the Powers Report text automatically during this
step, so spellings were checked against the corpus and Enron's own deal list rather than line by line
against the report **[TBD: do a manual check against Powers before submitting]**. Hit counts are
phrase matches; the BM25 ranking in step 5 weights terms differently, so the counts guide which terms to
keep but are not the final scores.

## References

Federal Energy Regulatory Commission. (2003). *Information released in Enron investigation* [Data set].
**[TBD: confirm the exact FERC citation, or drop it and cite Klimt & Yang only.]**

Klimt, B., & Yang, Y. (2004). The Enron corpus: A new dataset for email classification research. In
J.-F. Boulicaut, F. Esposito, F. Giannotti, & D. Pedreschi (Eds.), *Machine Learning: ECML 2004*
(Lecture Notes in Computer Science, Vol. 3201, pp. 217-226). Springer.
https://doi.org/10.1007/978-3-540-30115-8_22

Noever, D. (2020). *The Enron corpus: Where the email bodies are buried?* (arXiv:2001.10374). arXiv.
https://arxiv.org/abs/2001.10374

Powers, W. C., Jr., Troubh, R. S., & Winokur, H. S., Jr. (2002). *Report of investigation by the Special
Investigative Committee of the Board of Directors of Enron Corp.* Enron Corp. (filed with the U.S.
Securities and Exchange Commission).
https://www.sec.gov/Archives/edgar/data/0001024401/000090951802000089/big.txt

Winokur, H. S., Jr. (2002, May 7). *Statement before the Permanent Subcommittee on Investigations,
Committee on Governmental Affairs, United States Senate.*
https://www.hsgac.senate.gov/wp-content/uploads/imo/media/doc/winokur.pdf
**[TBD: confirm the hearing date and committee on the PDF.]**

Wikipedia contributors. (n.d.). Enron Corpus. In *Wikipedia*. Retrieved **[TBD: date]**, from
https://en.wikipedia.org/wiki/Enron_Corpus **[Optional; graders may prefer the primary sources above.]**
