# PRD: Sneak Peek

*Sneak Peek is an AI agent that checks whether a model's test score is real or fake. Time is limited, so it chooses its checks carefully. Final draft, for review before we build.*

## 1. Problem Statement

### What goes wrong

You train a model to predict something, like which customers will cancel a plan or which patients have a disease. You test it and it scores **97%**. But when it goes live, it works like a coin flip. The test score was fake. Something about the data or the test made the model look better than it really is.

The four most common causes:

1. **A column gives away the answer.** Example, in customer data: `retention_offer_sent` is filled in only after a customer says they want to leave. The model learns "offer sent = customer left". That is useless for customers who have not left yet.
2. **The same person or item is in both the training and the test data.** The model has already seen those rows, so the test is too easy. For example, the same customer, patient or machine can appear in many rows, with some rows in training and some in test. This is a real problem only if the model will be used on new people or items. If it will predict for ones it already knows, it may be fine.
3. **The model sees the future.** The data is in time order, but it was shuffled. So the model trained on newer rows and was tested on older ones.
4. **The data was prepared using everything before it was split.** Encoders, averages, column picking or balancing were done on the full data first, so information from the test leaked into training. This is very common.

### Why this is a real problem

- These mistakes are easy to make and hard to notice. A high score feels like success, so few people check.
- It happens in serious work too. Kapoor and Narayanan (2023) linked this kind of leakage to results that could not be repeated in many science fields.
- The damage shows up late, after the model is already in use or reported. Fixing it then is costly.
- Checking by hand takes experience, and which check to do first depends on the data.

### Why existing tools are not enough

Tools like Deepchecks, Evidently and Giskard run a **fixed list** of tests. Deepchecks already warns about some leaks, such as a column that predicts too well. Cleanlab finds wrongly labelled data. These tools catch many problems. But they do not choose *which* check to do next based on what the last check showed, and they do not think about how long each check takes. When some checks are slow and time is limited, a fixed order can waste the time on harmless checks and never reach the one that finds the real problem.

Prevention comes first. If you control the pipeline, the best fix is to stop the mistakes before they happen: split by group or by time, and fit every preparation step inside the training split. Researchers have also built static analyzers that read the code and warn about preprocessing and overlap leaks, and they found leakage in nearly 30% of more than 100,000 public notebooks. This tool does not replace these. It is for what they cannot cover: a pipeline you did not write and cannot change (a paper, a vendor, a teammate), leaks that depend on what a column means, and measuring how much of the score is fake. It treats the pipeline as a black box, retrains it and measures the effect. That costs more computing than reading code, which is why the time limit matters.

**Small leakage libraries also exist.** For example, ml-leakcheck checks data and code and has a pull-request gate, tabaudit audits tabular datasets for leakage, duplicates and label noise, and LeakLens reports what is left after a leak is removed. So the individual checks are not new. Related benchmarks, such as LeakBench for clinical modeling, study agents that introduce leakage themselves. As far as we found, none of these chooses which check to run next under a fixed computing budget.

### The problem in one sentence

Many small tools already run leakage checks. What we could not find is a tool that spreads a fixed computing budget across the checks, adapts to each result, and reports its false alarm rate. That is the gap. We also have to show that this smart choosing really beats simpler methods. That is what this project tests.

### Why time cost matters

On a small table of 10,000 rows, every check runs in seconds, so nobody would skip one. Time limits matter for big pipelines (for example, calculations over millions of rows, or tuning settings inside the pipeline) and for systems that check hundreds of models every day. The project includes such big cases. If time cost turns out not to matter, we say so honestly.

### The idea we are testing

It is already known that these flaws exist. It is only a guess that an agent which chooses checks smartly can save real time compared to simpler methods. This project tests that guess. If the guess is wrong, that is still a valid result.

## 2. Proposed Solution

### Overview

We build an **agent that checks a model's claimed score**. It works on models that predict from tables of data (for example, "will this customer cancel: yes or no" or "does this patient have the disease: yes or no").

You give it the data, the model and the score. It has a toolbox of **8 checks**. Some are quick and some are slow. It also has a **time limit that is not enough to run every check**. After each check, it looks at the result and picks the next one. At the end it writes a short report, and it is allowed to say "I can't tell".

The idea we test: choosing checks smartly under a time limit gives better answers per minute spent than simpler methods.

### What we give the agent

| What | Why the agent needs it |
| --- | --- |
| Raw data, before any cleaning or feature building | To redo the preparation inside a different split |
| Which rows were used for training and which for testing | To look for repeated rows between them |
| The pipeline in two separate steps: prepare the data, then train the model | To retrain with a different split, and to move the preparation inside the split |
| The model that was originally trained | To see which columns it relies on most |
| The claimed score, which kind of score it is, and which answer counts as "yes" | To repeat the claim using the same measure |
| The column that says which rows belong to the same person or item (for example, a customer ID), and the date column, if they exist | For the whole-group and time checks |
| Who the model is for: new people or items, or ones it already knows | Decides whether repeated people or items are a problem |
| A description of each column, including when it becomes known | For the "was it known?" check |

If something a check needs is missing, the agent skips that check and says "not enough information". It never guesses.

### The 8 checks

Checks 1 to 3 are quick and give hints. Checks 4 to 8 retrain the model, so they take longer.

| # | Check | What it does | What it tells us | Time cost |
| --- | --- | --- | --- | --- |
| 1 | One-column test | Tests how well each column alone predicts the answer | A hint of a leaking column. A column can also be strong for good reasons, and a leak spread over several columns can be missed | Low |
| 2 | Repeated-rows check | Looks for identical or almost identical rows in both training and test | How many test rows have a twin in training | Low |
| 3 | "Was it known?" check | The AI reads the column descriptions and says whether each column is known, not known or unsure at prediction time | A hint of a leaking column. A person should confirm | Low (AI time counted separately) |
| 4 | Shuffled-answers check | Repeats the data preparation and training with the answers shuffled randomly, many times | Leaks where the answers are used while preparing the data (encoding with the answers, or picking columns using the answers before the split). It does not find repeated rows | Medium |
| 5 | Remove-columns check | Removes the flagged columns and retrains | How much those columns matter. It does not prove a leak | Medium |
| 6 | Whole-group holdout | Retrains with some whole groups (all the rows of the same person or item) kept out of training | The score on people or items the model has never seen. It matters when the model is for new ones | Medium |
| 7 | Time split | Trains on older rows and tests on newer rows | The score when the test is in time order. A drop can be normal change over time, so it only means the original test was too optimistic, not that there was a leak | Medium |
| 8 | Prepare-inside-the-split check | Redoes the whole preparation using only training rows. Focused on mistakes that matter for tree-based models: encoding with the answers, averages over all data, balancing before the split, picking columns using the answers | A broken rule, and how much it changed the score | High |

Fitting scalers or gap-fillers on all the data is also reported as a broken rule. The agent then measures how much it changed the score. For some models (like tree-based ones) the change is often small, and for others (like linear models) it can be large, so nothing is assumed in advance.

Each check gives an **estimated time cost before it runs**, so the agent can compare "how much will I learn" with "how long will it take". The real time is logged too. The AI's own time and cost are reported separately from the model-training time. All checks are normal code, except check 3, which uses the AI.

### How the agent works

1. **Look (free).** Compare the claimed score with the score you get by always guessing the common answer. Look at class balance and which columns the model relies on. Check the split: do training and test share the same people or items, or overlap in time?
2. **Choose.** Pick the check that should teach the most for its time cost, using what it knows so far and the time left.
3. **Run and read.** Run it and record what it found and how long it took.
4. **Repeat** until the time is used up (keeping a small reserve) or the answer is clear.
5. **Measure.** Use the reserve for one last retraining without the problems found.
6. **Report.**

Version 1 uses an AI (an LLM) to choose, in a plain Python loop (LangGraph is optional). A small learned chooser (a contextual bandit) is a bonus goal. We decide how it learns before building it.

### What the agent remembers

The checks share one notebook of what has been found (leaky columns and split problems). When a leak is confirmed, later checks run without it. Otherwise a strong leak would hide other problems. Checks that were not run are never treated as "no problem here"; the report lists them. If time runs out after a leak is found but before the final retraining, the effect is reported as "not measured". We never fill in a made-up number.

### How the agent decides (rules and statistics)

- **Main score:** PR-AUC (a score that works well when the "yes" answer is rare), shown next to how rare "yes" is. The original score also stays visible. F1 is used only with a cut-off chosen without looking at the test.
- **What counts as a real finding:** the score change, measured on the same rows with both versions, must be clearly more than chance (the 95% range does not include zero). It must also be bigger than a size set before testing begins. Starting values: a drop of 10 points or more is major, 3 to 10 is minor, under 3 is noise.
- **Chance range:** resample the test predictions (not the whole retraining, which is far too slow). For grouped or time data, resample whole groups or time blocks. Repeat with different random seeds.
- **Picking checks changes the odds:** the agent picks checks based on earlier results and then reports the biggest finding. That makes false alarms easier. So the final score is measured on a separate, untouched part of the data, and the false alarm rate is measured on clean practice cases.
- **When we say "leak":** only the leak-specific checks (1, 2, 3, 4 and 8) can support that word. Whole-group holdout and time split only show how the score changes. A drop in the time split alone is reported as "the original test was too optimistic for time-ordered data".
- **Repeated people or items** are a problem only if the model is for new ones.
- **Removing a column** only shows how much it matters. It never proves a leak by itself.

### What the report looks like

The report has three parts: **Sure about** (hard evidence, like test rows with a twin in training, or a column that the description says is recorded after the outcome), **Looks suspicious** (hints), and **Effect on the score** (measured). It also lists the checks that were not run. It can say "I can't tell" or "several problems are possible".

The corrected number is called the **score under the stated clean test**. It comes with its chance range and the "always guess" score next to it. It is not called the "true score", because whole-group holdout and time split measure different situations. If no fair test is possible, the report says "can't be measured".

### Worked example

Here is one example, using customer data. A churn model turns 2 million event rows into 10,000 customers (27% of them leave). Retraining its full pipeline takes about 20 minutes, so the time limit matters. It claims 97% correct and a PR-AUC of 0.96. Always guessing "nobody leaves" would give 73% correct and a PR-AUC of 0.27. So the claim looks suspicious.

- **Look (free):** training and test share no customers, and the split is in time order, so a customer or time problem looks unlikely. One column has about 80% of the model's attention.
- **Check 1, one-column test (low):** `retention_offer_sent` alone predicts who leaves with a score of 0.98 out of 1.
- **Check 3, "was it known?" (low):** the column description says it is filled in when a customer calls to cancel. So it is not known at prediction time. This is strong evidence of a leak.
- **Check 5, remove the column (medium):** retraining without it drops PR-AUC from 0.96 to **0.52**, and the drop is clearly more than chance. That is a major effect, and it is also the final measuring step.

The time is almost used up. The shuffled-answers check, the time split and the prepare-inside-the-split check were not run, and the report says so. A simple rule like "repeated IDs, so run whole-group holdout" would have wasted a medium-cost run on a check that the look step had already made unlikely.

Report: **Sure about:** the column is recorded after the outcome. **Effect on the score:** PR-AUC of 0.52 when retrained without that column (range 0.49 to 0.55), compared with 0.27 for guessing. So the model has some real skill, but not much. **Not checked:** shuffled answers, time split, prepare-inside-the-split. If the score had fallen to 0.27 or lower, the report would say the model has no skill beyond guessing the common answer.

### How we will test it

**Practice cases.** Most come from code that plants flaws into 10 to 15 clean datasets from different fields (for example, customers, patients, loans and machines). A few are big, slow pipelines (about 1 million rows). Another 10 to 15 cases are real or held-back examples, each with proof that it is leaky. The planted flaws: a leaking column (weak to strong), repeated rows across the split, ignored time order, preparation mistakes (encoding with the answers, averages over all data), and several flaws at once. Some cases hide the column names (`col_17`). Some are **decoys**: they have dates and repeated IDs but were split correctly, and the real leak is somewhere else. Some are **clean cases** with no flaw, including ones with columns that are legitimately strong.

**Not fooling ourselves.** Cases made from the same dataset stay together when we split practice cases from final test cases. We lock the thresholds, the prompts and the tuned check order before the final run.

**Correct answer.** Every case has a fair "clean test" and its correct score, written down before any agent runs. The agent never sees it.

**Flaw types we hold back.** No check is built for them. Success means saying "I can't tell" or "several problems are possible", not naming the flaw.

**Column descriptions.** The "was it known?" check depends on column descriptions, so they must not give the answer away by design. For planted cases, the description of a leaky column is written in one of four styles: clear, vague, silent or misleading, and the style is saved in the answer key. Results for check 3 are reported separately for each style. For real cases we use the dataset's own documentation.

**Written predictions.** Before the final run, we write down where we expect the agent to beat the simple rules (for example decoys, multi-flaw cases and heavy cases at low budgets) and where we expect a tie. We report results by case type (planted flaw, decoy, multi-flaw, clean, real, held-out flaw type and heavy), so a tie is still a finding.

**Compute plan.** Retraining is the expensive part, so each check is run at most once for each case and each set of removed columns, and the result and real seconds are saved. Every method and budget level is then replayed from the saved results. We write the compute plan before the first sweep, keep the 1-million-row cases to 3 or fewer, and report the cost per case.

**Methods we compare against (same time limit):**

- Best fixed order (tuned on practice cases only)
- Simple rules that look only at the first summary (repeated IDs: run whole-group holdout; date column: run time split; one dominant column: run the one-column test)
- Simple rules that also react to results (they see the same results as the AI agent)
- The AI agent
- Random choice
- A plain AI with no checks, given only the score and the column names
- A perfect "oracle" that knows the flaws (defined for one flaw and for several)
- Deepchecks, a static code analyzer and the closest small libraries (ml-leakcheck, LeakLens), as existing tools

Each method runs at several time limits: 25%, 40%, 60% and 100% of the time needed to run all checks. We plot how good the results are against the time used.

**What we measure:**

- How often it finds the real flaw
- How often it names the right flaw ("can't tell" counted separately)
- False alarms on clean cases
- How far its score is from the correct score
- Time per audit, with model-training time and AI time reported separately

We give confidence ranges, grouped by source dataset. The AI's randomness setting and the seeds are fixed, runs are repeated, and every step is logged.

**Honest results.** If the "rules that react to results" method matches the AI agent, or if all checks fit in the time limit even at realistic size, we report that as the result. The write-up also includes at least one case where the agent was wrong, and why.

### Scope

**In scope:** table data with yes/no predictions, any model that follows the usual fit-and-predict pattern (gradient boosting is the main one we test), the 8 checks with time costs, the shared notebook, the three-part report, the practice cases with decoys and clean cases, and the comparison with other methods. Results apply only to what we actually tested, so we do not claim it works for every model or dataset.

**Out of scope for version 1:** deep learning, images and text, fixing the flaws automatically, a web app, fairness, drift monitoring, explaining models, and checks for test-set reuse or data shift (maybe later). Two bonus goals if time allows: a learned chooser, and a check that trains a classifier to tell training rows from test rows.

### How general is it?

**Short answer:** it is built to work with different datasets and different models, but version 1 is only tested on a limited set. We will not claim it works for everything.

**Nothing is hardcoded to one dataset or model:**

- **Columns:** the agent never relies on column names. The user says which column is the answer, which column says which rows belong to the same person or item, and which one holds the date. Customers are only an example; the same idea applies to patients, loans, machines or anything else whose rows belong to a person or thing. If one is missing, the checks that need it are skipped.
- **Models:** the agent only needs to retrain the pipeline on a new split and get predictions from it. Any model that follows the usual fit-and-predict pattern (for example, scikit-learn style) can be plugged in.
- **Time costs:** they are estimated by timing a small sample run of the user's own pipeline, not taken from fixed numbers.
- **Settings:** the score type, the size thresholds (the 10 and 3 points), the time limits (25%, 40%, 60%, 100%), the number of shuffles and the random seeds all live in one settings file. The values in this PRD are starting values.
- **Check 8:** it reports broken rules and measures the change, so it works for any model. How big the change is depends on the model.

**What is limited in version 1:**

- Tables of data only (no images or text).
- Yes/no predictions. Predictions with several categories, or numbers, need a different score. Most checks carry over, so that is a later step.
- Data that fits on one machine. Very large data is sampled for the checks.
- The main tests use gradient boosting. We add a small test with one other model type (for example logistic regression) to show the agent is not tied to one model.
- The checks cover four kinds of flaw only.

### What could go wrong

- **The time limit feels fake.** On small data every check is quick. Fix: include big slow cases, test several time limits, and report honestly.
- **Simple rules may be as good as the AI.** That is a real result, and we report it.
- **The AI may guess the leak from column names.** Fix: hide names, and use leaks that need the column descriptions to spot.
- **Our test cases may be too easy.** Fix: held-back flaws, decoys, real leaky datasets, and splitting by source dataset.
- **Luck and cherry-picking.** Fix: a separate untouched test part, careful score comparisons, and thresholds fixed in advance.
- **Building too much.** If we fall behind, cut to 6 checks and protect the testing. Cut order: first the shuffled-answers check (check 4, narrow and expensive), then, only if still needed, the "was it known?" check (check 3). Keep the benchmark and the baselines either way.
- **Believable flawed data takes the longest to make.**

### Time needed

About **6 to 8 weeks**: weeks 1 and 2 for the inputs, time costs, practice-case generators and correct answers; week 3 for the 8 checks; week 4 for the agent and report; weeks 5 and 6 for comparisons, time-limit tests and results; weeks 7 and 8 for the write-up, the failure case and spare time.

### Why this project is worth building

It mixes ML knowledge (leaks, splitting, testing, uncertainty) with agent building (making decisions under a time limit). Its value comes from a fair test, not from the word "agent". A resume line to aim for, with real numbers filled in only after testing: *"Built an auditor that checks tabular ML test scores under a time budget; compared an AI chooser against rule-based and fixed-order methods on N leak cases and clean cases at the same time budget, measuring correct findings, false alarms, score error and time cost."*
