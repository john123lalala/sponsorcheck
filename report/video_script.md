# SponsorCheck video script (about 4–4.5 minutes)

## Slide 1: SponsorCheck

Hi, I'm Xin Zhang. My project is SponsorCheck: a model that reads a job posting and tells international students whether it excludes candidates who need visa sponsorship.

## Slide 2: Problem Definition

First, the problem.

## Slide 3: Problem: can I even apply to this job?

Every U.S. job posting has one sentence about work authorization, and it's often indirect: 'unable to sponsor', 'must be a U.S. person' for export control, or 'able to obtain a Secret clearance', which means citizenship. Some sentences only look similar, like an equal-opportunity statement that mentions citizenship. As an international student I read dozens of these a day, and a mistake either wastes an application or hides a job that would accept me. Since hiding an open job is the costly error, precision on the excluded class matters most.

## Slide 4: 2. Approach

Next, the approach.

## Slide 5: Machine learning pipeline

The input is a long posting, about 4,600 characters, mostly about the job itself. So I first extract the title and every sentence about sponsorship, citizenship, export control, clearance or work authorization. A classifier turns that into a probability that the posting excludes people who need sponsorship. Here are two real test postings: one that only considers citizens and green-card holders, and an equal-opportunity statement that is not an exclusion.

## Slide 6: Three models on the same input

I compare three models on the same input. A keyword rule, which the TA suggested because the inputs come from keyword search. A TF-IDF and logistic regression baseline. And my proposed model, DistilBERT, a small transformer fine-tuned end to end, because context should separate look-alikes like 'we do sponsor' and 'we do not sponsor'. Every hyperparameter, including three seeds per DistilBERT setting, was chosen on validation only.

## Slide 7: Data collection and curation

For training, I took posting URLs from the public SimplifyJobs lists and fetched the full text from company job-board APIs: 1,386 postings from 680 companies, labeled with LLM help under a written guideline. The test set is the part I designed: 47 companies across six sectors, up to five postings each, and I labeled all 201 myself from the full text, flagging 42 hard cases. No test company appears in training.

## Slide 8: 3. Results

Now the results.

## Slide 9: Results on unseen companies

Here's the surprise. On validation, which comes from the same listing source as training, DistilBERT reaches 0.99 F1. On my test set of new companies it drops to 0.85, below the keyword rule and TF-IDF at about 0.92. Its precision is fine; it misses about a quarter of the exclusions.

## Slide 10: Analysis: a learned shortcut

Why? Varda says it only hires U.S. persons who can access its technology without an export license. That's an exclusion, but DistilBERT gave it 0.001. In my training data, 14 of the 18 postings that mention an export license are labeled zero, because the company will apply for a license or only 'may' decline. In the test set the phrase means the opposite, and DistilBERT scored all 11 of those exclusions below 0.5, so it most likely learned the phrase, not the logic. On the right: the learned models made no false positives on look-alike hard cases, where the rule made five; no model understood 'authorized to work on an ongoing basis'; and reading the full posting instead of the extracted sentences drops TF-IDF from 0.92 to 0.77.

## Slide 11: Conclusion and takeaways

So the input representation mattered more than model size, and a validation set from the same source hid the bigger model's shortcut. Next time I'd build validation like the test set, label at the sentence level, and combine the rule with a model in a browser extension that shows the evidence sentence. The hardest part was that many labels are judgment calls.

## Slide 12: Thank you.

Code and data are on GitHub. Thank you.
