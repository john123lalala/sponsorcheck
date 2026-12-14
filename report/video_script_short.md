# SponsorCheck video script, short version (~400 words, about 4:15 at your pace)

## Slide 1
Hi, I'm Xin Zhang. SponsorCheck reads a job posting and predicts whether it excludes candidates who need visa sponsorship.

## Slide 2
First, the problem.

## Slide 3
Every U.S. posting has one sentence about work authorization, and it's often indirect: "unable to sponsor", "must be a U.S. person", or "able to obtain a Secret clearance". Some only look similar, like equal-opportunity text that mentions citizenship. Misreading them wastes applications or hides real jobs, so precision on "excluded" matters most.

## Slide 4
Next, the approach.

## Slide 5
Postings are long, so I first extract the title and every sentence about sponsorship, citizenship, export control, clearance or work authorization. A classifier turns that into a probability of "excluded". Here are two real test postings: a citizens-only one, and an equal-opportunity statement that is not an exclusion.

## Slide 6
I compare three models on the same input: a keyword rule, which the TA suggested; a TF-IDF plus logistic regression baseline; and my proposed model, DistilBERT, fine-tuned end to end, because context should separate look-alikes like "we do sponsor" and "we do not". All hyperparameters were chosen on validation.

## Slide 7
Training data: 1,386 postings from 680 companies, fetched from public job-board APIs and labeled with LLM help under a written guideline. The test set is mine: 47 companies across six sectors, and I labeled all 201 postings from the full text, with 42 hard cases. No test company appears in training.

## Slide 8
Now the results.

## Slide 9
On validation, from the same source as training, DistilBERT reaches 0.99 F1. But on my new companies it drops to 0.85, below the keyword rule and TF-IDF at about 0.92. Its precision is fine; it misses about a quarter of the exclusions.

## Slide 10
Why? Varda only hires U.S. persons who can access its technology without an export license, a clear exclusion, yet DistilBERT gave it 0.001. In training, most postings that mention an export license are labeled zero, so it likely learned the phrase, not the logic. Also, the learned models avoided all five look-alike false positives the rule made, and using full postings instead of extracted sentences drops TF-IDF from 0.92 to 0.77.

## Slide 11
So representation mattered more than model size, and a validation set from the same source hid the shortcut. Next, I'd build validation from new companies, add more varied wording, and combine the rule with a model in a browser extension.

## Slide 12
Code and data are on GitHub. Thank you.
