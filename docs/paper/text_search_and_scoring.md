# Text Search and Scoring Method (Steps 5 and 6)

*Draft by Andrew Naidenov for Duc Huy to merge. Nov 24: Duc Huy updated the step 4 bonus sentence, the Results paragraph and the table to match steps 4 and 7 (numbers from `docs/paper/NUMBERS.md`); Andrew to review. Citations are in MLA format to match the rest of the paper; Works Cited entries are included below. Drafted with assistance from Claude (AI); include in the AI disclosure.*

After cleaning the emails (Step 2) and identifying the relevant network (Step 4), the text analysis had two goals: identify emails discussing specific SPE deals and rank those emails by how strongly they indicated potential wrongdoing. This ranking helped reviewers in Step 8 prioritize the most relevant conversations. The analysis is implemented in `scripts/05_keyword_ranking.py` and `scripts/06_sign_scoring.py`. It processes all 206,607 cleaned emails in approximately two minutes, with an additional 17-minute initial run to generate text embeddings.

## Step 5: Finding SPE Emails and Ranking Them by Keywords

**Identifying deal-related emails.** We first searched email subjects and bodies for the names of SPE vehicles and deals listed by the team in `lists/deals.txt`, which was checked against the Powers Report. Examples included LJM2, Chewco, Talon, and Raptor. This search returned 737 emails.

We manually reviewed 20 randomly selected matches for the two names that most frequently appeared without other deal references. Most emails containing "JEDI" discussed legitimate partnership business, so we retained them. "Rhythms," however, produced mostly unrelated results: 15 of the 20 sampled emails referred to things like circadian rhythms, `@rhythms.net` addresses, or telecom newsletters. We therefore retained only emails referring to Enron's Rhythms shares or their hedge (for example, "Rhythms stock" or "Rhythms sale"). Later review also identified two false matches: "Raptor Center," referring to a bird sanctuary, and "Pronghorn I/C," referring to a pipeline project. After removing these false matches, 694 emails remained.

**Removing news and retrospective discussion.** Our definition of relevant evidence excluded news coverage and later discussions of the deals. We removed 146 emails containing news-related subject lines (such as "Enron Mentions" and VentureWire), references to news publications or copyright notices in their bodies, and document-preservation notices from October and November 2001 that listed LJM deals by name. We reviewed all 146 subject lines to verify that the filtering rules were working as intended. This left 548 candidate emails.

**Keyword ranking.** We ranked the remaining emails using BM25, a widely used search-ranking method also used by Elasticsearch (Robertson and Zaragoza). BM25 gives higher scores to emails containing relevant search terms, particularly terms that are uncommon across the collection. It also accounts for repeated terms without automatically favoring longer emails.

We implemented BM25 using Elasticsearch's default settings (k1 = 1.2, b = 0.75), measuring term rarity across all 206,607 cleaned emails. Multi-word search terms, such as "credit capacity" and "off-balance-sheet," were treated as complete phrases. The search terms came from the team's 66-term list in `lists/terms.txt`, which was developed around the signs of potential wrongdoing.

To reduce irrelevant matches, we reviewed up to 20 randomly selected candidate emails for each search term. We removed 10 terms whose results frequently reflected unrelated meanings. For example, "guarantee" often appeared in statements such as "I cannot guarantee the quality of the final product," while "loan" frequently referred to unrelated project financing. Each removed term and the reason for its removal is documented in `lists/step5_dropped_terms.txt`.

## Step 6: Scoring Emails Against the Signs of Wrongdoing

Keywords alone can miss relevant emails that describe suspicious activity using different language. Step 6 therefore used semantic similarity to identify emails based on their meaning rather than exact word matches.

**Describing the signs.** For each of the nine signs identified in Section [X], we wrote a short, two-sentence description of what an email demonstrating that behavior might contain. These descriptions are stored in `lists/sign_descriptions.csv`.

For example, the description for "capacity patching" explains that an employee might indicate a Raptor entity no longer has sufficient value to cover its hedges and propose adding Enron shares, capital, or restructuring the entity to avoid reporting a loss.

Importantly, these descriptions were written before Step 7 and did not reuse language from the validation emails. This helped reduce the risk of tailoring the descriptions to match emails we already knew were relevant.

**Scoring emails.** We used Sentence-Transformers (Reimers and Gurevych), specifically the pretrained `all-mpnet-base-v2` model. The model converts text into numerical representations called embeddings. Texts with similar meanings tend to have embeddings that are closer together, even when they use different words.

We measured this similarity using cosine similarity. Higher scores indicate greater semantic similarity between an email passage and a sign description, although similarity scores do not establish that two texts have identical meanings.

Because relevant information can be buried in long emails, we divided each email into passages of approximately 120 words, with a 60-word overlap between consecutive passages. Each email received a score for each sign based on its most similar passage. The 548 emails produced 2,136 passages in total.

**Excluding emails after the October 16 announcement.** Our initial results showed that emails sent on or after October 16, 2001, dominated the highest-scoring results. On that date, Enron announced a $1.01 billion after-tax third-quarter charge and a $1.2 billion reduction in shareholders' equity associated with entities involving LJM2 (Herdman).

In the following weeks, internal communications, including all-employee meeting notices, SEC inquiry memoranda, and analyst-call notes, frequently summarized the LJM situation. As a result, these emails matched multiple signs of wrongdoing despite primarily describing the situation rather than documenting the underlying transactions. They accounted for 29 of the 52 emails that initially passed our scoring criteria.

To focus the analysis on communications preceding the public announcement, we excluded emails sent on or after October 16 from the final ranking. This left 448 in-scope candidates. We retained the 43 excluded emails that would otherwise have passed the scoring criteria in a separate dataset for reference. This cutoff represents a methodological decision made after reviewing the initial results, and its effect should be considered when interpreting the findings.

**Combining the signs.** An email was considered to contain a particular sign when its similarity score ranked within the top 5% of the 448 in-scope candidates for that sign. Because every candidate already referenced an SPE deal, each email satisfied the first part of our definition.

An email passed the final scoring criteria if it demonstrated at least two signs. We counted avoidance-related language (such as "call me" or "don't forward") as half a sign because this language can also appear in ordinary business communications.

The purpose of requiring multiple signs was to reduce the likelihood that an innocent email would be flagged based on a single coincidental match. Emails were ranked first by the number of signs identified and then by their average similarity score. The method also adds a half-point ranking bonus when a sender or recipient belongs to the network cohort identified in Step 4, or when a thread includes participants from both the Enron and LJM sides; these bonuses change the ranking but not which emails pass (Section 4.5).

**Results.** This first pass identified 45 emails across 32 threads. In Step 7 (Section 4.5), we tested the threshold against five events documented in the Powers Report: the two-sign rule caught four of them, and lowering it to 1.5 signs caught all five without letting more routine emails through. The final review list therefore contained 51 emails across 34 threads. The highest-ranked threads included an August 2001 email forwarded from Andrew Fastow titled "Private Equity Transactions and LJM2," an April 2000 Talon analysis, a March 2001 Raptor restructuring discussion, the "Raptor 2 hedge" thread, and Vince Kaminski's October 2001 "LJM/Raptor valuations."

A high score indicates that an email discusses concepts associated with our defined signs; it does not establish wrongdoing. Some highly ranked threads involved routine legal paperwork, such as determining who was authorized to sign documents for LJM. For this reason, two reviewers evaluated the highest-ranked threads against a written checklist in Step 8.

| Step | What it did | Emails in | Emails out |
|---|---|---:|---:|
| 5a | Identify emails naming an SPE vehicle or deal | 206,607 | 737 |
| 5b | Remove false matches (Rhythms, Raptor Center, Pronghorn I/C) | 737 | 694 |
| 5c | Remove news, forwarded articles, and document-preservation notices | 694 | 548 |
| 6b | Exclude emails sent on or after October 16, 2001 | 548 | 448 |
| 6c | Require an SPE deal reference and at least two signs | 448 | 45 |
| 6d | Group qualifying emails into threads | 45 | 32 |
| 7b | Tuned rule from Step 7: at least 1.5 signs | 448 | 51 |
| 7c | Group qualifying emails into threads (review list for Step 8) | 51 | 34 |

## Limitations and Potential Improvements

With more time, we would manually label several hundred emails and use those examples to train a classifier rather than relying on a fixed top-5% threshold for each sign. The current threshold is relative to the other 448 candidate emails. Consequently, it does not account for how common or rare a particular sign actually is. We would also test additional embedding models because `all-mpnet-base-v2` was trained on general text rather than financial and legal communications from 2001.

Some limitations cannot be addressed through better text analysis alone. The email collection is incomplete: Fastow, Glisan, Kopper, Causey, and McMahon did not have their own mailboxes, important attachments such as deal memoranda are missing, and many decisions were made in meetings or over the phone.

Most importantly, the accounting purpose behind a transaction is rarely stated explicitly in an email. Text analysis can therefore help identify and prioritize potentially relevant communications, but it cannot independently establish intent or prove wrongdoing. Those conclusions require human review and additional supporting evidence.

## Works Cited

Herdman, Robert K. "Testimony Concerning Recent Events Relating to Enron Corporation." *U.S. Securities and Exchange Commission*, 12 Dec. 2001, www.sec.gov/news/testimony/121201tsrkh.htm.

Reimers, Nils, and Iryna Gurevych. "Sentence-BERT: Sentence Embeddings Using Siamese BERT-Networks." *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing*, Association for Computational Linguistics, 2019, pp. 3982-92, doi.org/10.18653/v1/D19-1410.

Robertson, Stephen, and Hugo Zaragoza. "The Probabilistic Relevance Framework: BM25 and Beyond." *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, 2009, pp. 333-89, www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf.