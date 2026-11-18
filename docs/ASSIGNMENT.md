# Part 2 Assignment (Enron) - summary of the Canvas instructions

Check Canvas for the due date and anything that has changed.

## What to do
- Group of 3-4. Merge the members' Part 1 proposals into one approach (it may differ from any single proposal).
- Implement a strategy that filters the emails down to those showing your defined wrongdoing.
- Find about 5 emails that show signs of wrongdoing ("almost certainly shouldn't be 50").
- Document how the strategy got the results.
- Write a **10-30 page** paper (appendixes and emails count). It must cover:
  1. The definition of wrongdoing
  2. The strategy used to find emails
  3. The set of emails that indicate wrongdoing
  4. Was the set good? Why or why not?
  5. What problems would you fix next time?
  6. What problems are unfixable about this approach?
- All group members' names on page 1. Group number in the file name. One member submits on Canvas.

## Data
- Course Elasticsearch server: `http://18.188.56.207:9200` (Elasticsearch 7.16.2, index `enron`, 517,401 emails).
  No login. Fields: `sender`, `recipients`, `cc`, `bcc`, `date`, `subject`, `body`; mailbox owner is the start of `_id`.
- Starter notebook `Enron_Query_Elasticsearch-1-1.ipynb`: download from the Canvas Data Access page and put it in `notebooks/`.
- Zipped JSON of all emails: https://s3.amazonaws.com/inta.gatech/inta6450-emails.zip (put in `data/`, not committed).
- Query language reference: https://www.elastic.co/guide/en/elasticsearch/reference/7.16/query-dsl.html

## Rubric (30 points, 5 each)
| Criterion | Full marks (5) |
|---|---|
| Mechanics | Professional format, little to no grammar/spelling errors, sources correctly cited |
| Completeness, quality, synthesis | Meets all requirements; clear analytic path to evidence of wrongdoing |
| Wrongdoing defined | Clear operational definition that is the reference point for the whole paper |
| Process / methodology | Every step from the full corpus to the final emails is clear and fits the definition |
| Email content | 5-8 emails identified; content shown in full text or accurate summary |
| Email analysis | Each email analyzed thoroughly: what proves or disproves the specific wrongdoing |

Watch out: summaries must match what the email actually says ("falsified or poorly extrapolated" summaries lose points). Analyze every email separately, never merge five into one summary.
