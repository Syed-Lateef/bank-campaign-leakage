# Who should the bank call first?

A bank wants to offer customers a **term deposit**. Customers leave their money in the bank for a fixed time and earn interest.

Imagine you’re managing the calls. You have **12,357 names** and enough time to call **2,471** of them, about one in five. How can you choose the people most likely to accept?

## Two ways to choose whom to call

1. **Pick at random.** Imagine drawing 2,471 names from a hat. Everyone has the same chance of being called.
2. **Use past replies.** Start with customers who accepted an earlier offer. The bank’s older records showed they were more likely to say yes again. Complete the list using the order explained below.

I tested both methods on real records from a Portuguese bank. First I hid the results of the new offer. Once I’d chosen the lists, I checked **how many customers on each list actually opened a deposit**.

![Out of 2,471 names, about 607 opened a deposit when chosen at random and 1,078 when chosen using past replies.](results/chart.svg)

**Using past replies identified about 471 more customers who opened a deposit.** Both lists were the same size. These counts are averages because drawing names again can change who gets picked.

The bank already made these calls. The records tell us who opened a deposit, but they can’t tell us who would have done so even without a call.

## Where data leakage comes in

One more clue looks promising. Customers who opened a deposit often spent longer on the phone. If we let the selection rule see how long each new call lasted, the estimate rises to **1,483 out of 2,471**.

There’s a catch. When you sit down to choose whom to call, those conversations haven’t happened yet. Using information that only becomes available later to make an earlier decision is called **data leakage**.

## 1. What does the data look like?

The [UCI Bank Marketing collection](https://archive.ics.uci.edu/dataset/222/bank+marketing) contains four files. I used **bank-additional-full.csv**, the version with 41,188 records in date order from May 2008 to November 2010. It contains 20 inputs and one answer. Some campaigns required several attempts. There’s no customer ID, so I count one name per record. We can’t count unique customers or estimate the total number of phone attempts required.

Of the 41,188 records, **4,640 ended in a deposit** and 36,548 did not. That’s 11.27% overall.

### Six rows from the file

| Record | Previous campaign (`poutcome`) | Latest call (`duration`) | Deposit opened (`y`) |
|---:|---|---:|---|
| 29,167 | success | 345 seconds | yes |
| 28,845 | success | 119 seconds | no |
| 28,871 | failure | 944 seconds | yes |
| 28,834 | failure | 804 seconds | no |
| 28,832 | nonexistent | 299 seconds | yes |
| 28,833 | nonexistent | 193 seconds | no |

These are the first yes and first no for each previous result in the test period, counting from one after the header. They illustrate possibilities. The sample is deliberately balanced, so don’t use it to estimate how common a yes was.

- **Before dialling**, a previous success, failure or absence of a prior campaign is available. `nonexistent` means no prior campaign, which is different from a failure.
- **After the call**, we know its duration in seconds. Look at row 28,834. Even a conversation lasting over 13 minutes ended in a no.
- **When scoring the list**, the deposit outcome tells us whether the selection included a sign-up. The later answers never decide the ranking.

## 2. How I prepared and checked the data

1. Verify the source ZIP against a fixed SHA-256 checksum, open the nested archive and read the semicolon-separated file without shuffling.
2. Check that every outcome is yes or no, every previous result belongs to one of the three groups and every duration is a non-negative integer. All records passed. There were no blank fields. 10,700 rows contained the word `unknown` elsewhere, in columns the rule doesn’t use.
3. Keep all four zero-second calls. Excluding a row because of its eventual duration would already reveal something about the future. Keep the 12 exact repeats beyond their first occurrences too. Matching fields alone can’t prove duplicate customers.
4. Reserve the **first 28,831 records** to learn the order and the **last 12,357** to test it. The earlier data had 1,606 sign-ups (5.57%). The later data had 3,034 (24.55%). If we draw names at random from the later records, we expect about 24.55% of those chosen to have opened a deposit.

![Sign-up rates in ten blocks rise from 2.77% in the first to 45.93% in the last.](results/timeline.svg)

Each full bar represents 100% of about 4,119 consecutive records. Dark blue shows the share who opened a deposit and grey shows the rest. For example, 114 of the first 4,118 signed up (2.77%). The blocks can span different lengths of time. A random split would mix the very different early and late campaigns.

## 3. How I chose 2,471 names from 12,357

### A. Pick at random

Choosing 2,471 of the 12,357 later records at random should pick up about 607 of the 3,034 sign-ups. The calculation is `2,471 × 3,034 ÷ 12,357`. Using the average across possible lists avoids luck from a single draw.

### B. Use past replies

I grouped the earlier records by the outcome of the previous campaign and counted how often each group signed up.

| Order | Previous campaign | Earlier sign-ups | Rate used to rank | Later sign-ups |
|---:|---|---:|---:|---:|
| 1 | Said yes | 7 of 50 | 15.38% | 887 of 1,323 |
| 2 | Said no | 56 of 952 | 5.97% | 549 of 3,300 |
| 3 | No earlier offer | 1,543 of 27,829 | 5.55% | 1,598 of 7,734 |

**Why isn’t 7 out of 50 shown as 14% in the ranking?** Small groups can look perfect after a single lucky result. For ranking only, I added one imaginary yes and one no to each group. That gives `(7 + 1) ÷ (50 + 2) = 15.38%`. These adjusted scores order the list. The charts and evaluation use the real counts.

![Earlier and later results for each history. Previous success stayed first while the other groups reversed order.](results/history.svg)

The number who had said yes before grew from 50 out of 28,831 to 1,323 out of 12,357. In the earlier records, customers who said no had a slight edge over those with no earlier offer. In the later records, those with no earlier offer did better (20.66% versus 16.64%). Reordering them after seeing the test answers would give a misleading estimate.

### How the second list adds up

| Earlier offer | Group size | Selected | Expected sign-ups |
|---|---:|---:|---:|
| Said yes | 1,323 | 1,323 | 887 |
| Said no | 3,300 | 1,148 | ≈191 |
| No earlier offer | 7,734 | 0 | 0 |
| **Total** | **12,357** | **2,471** | **≈1,078** |

After choosing all 1,323 customers who said yes before, I still needed 1,148 more names. The 3,300 customers who said no before all have the same score. A fair draw from that group would include `1,148 × 549 ÷ 3,300 ≈ 191` sign-ups on average. This explains the decimal counts in the CSVs. Adding 887 and about 191 gives about **1,078**. The list is now full, so nobody from the third group gets picked.

### C. Use call length too, to demonstrate the mistake

Split each past response into five call-length bands. The boundaries are 60, 180, 360 and 600 seconds. A call at a boundary goes into the longer band. This makes 15 groups. Score them using the same earlier counts and adjustment as above.

![Among later calls, none under one minute ended in a deposit. About 62% of calls lasting at least ten minutes did.](results/duration.svg)

An interested customer may stay on the line to finish the paperwork. This chart doesn’t tell us that making a call last longer will sell more deposits. In either case the final duration is unavailable when the team builds its list.

## 4. What the results mean

The same 1,078 customers answer two different questions.

- **Deposit rate.** How many people **on the call list** opened a deposit? About 1,078 out of 2,471, or **43.63%**.
- **Reach.** How many of **everyone who opened a deposit** did the list include? About 1,078 out of 3,034, or **35.53%**. This is also called recall.

| How I chose 2,471 names | Opened a deposit (estimate) | Deposit rate | Reach | Usable before calling? |
|---|---:|---:|---:|---|
| Pick at random | 607 | 24.55% | 20.00% | Yes |
| Use past replies | 1,078 | 43.63% | 35.53% | Yes |
| Use call length too | 1,483 | 60.03% | 48.89% | No |

- **Using past replies** identified about 1.78 times as many deposit customers as picking at random. The deposit rate was 19.08 percentage points higher.
- **The cost of a short list** was about 1,956 missed sign-ups. About 1,393 selected records still ended in a no.
- **Using call length too** put about 405 more deposit customers on the list than using past replies alone. That apparent advantage of 16.40 percentage points depends on call length.

### What if the team could call more people?

| Share selected | Names on the list | Expected deposits using past replies | Deposit rate | Reach |
|---:|---:|---:|---:|---:|
| 10% | 1,235 | 828 | 67.04% | 27.29% |
| 20% | 2,471 | 1,078 | 43.63% | 35.53% |
| 30% | 3,707 | 1,284 | 34.63% | 42.31% |
| 50% | 6,178 | 1,757 | 28.44% | 57.92% |
| 100% | 12,357 | 3,034 | 24.55% | 100.00% |

![The share of deposits found climbs as the list expands, while the sign-up rate falls after the first group runs out.](results/tradeoff.svg)

A 10% list fits entirely inside the top group. Its 67.04% sign-up rate even beats the flawed rule’s 65.72%. A leak is a timing error whether it wins or loses. Expanding from 10% to 20% adds 1,236 names for about 250 more sign-ups. At 100%, every method selects everyone. Choosing the most profitable budget would require costs and deposit values that the file doesn’t provide.

### Was the advantage consistent?

A team may need to fill a quota every period. I kept the original scores but now chose 20% **separately** from each of the three later blocks. Rounding down to whole records gives 823 names in each, or 2,469 in total. The main test chose 2,471 names from all three periods combined.

![Random versus past response in blocks 8, 9 and 10. Most of the advantage came in the last block.](results/stability.svg)

Using past replies essentially tied picking at random in block 8 (11.92% versus 11.99%), edged ahead in block 9 (17.68% versus 15.73%) and jumped ahead in block 10 (72.67% versus 45.93%). The last block alone contained **1,039 of the 1,323** customers who had said yes before. The overall result hides how unevenly the rule performed.

### What I’d do next

Test the two methods on a fresh, eligible audience. Randomly split that audience into two halves, have both teams call the same number of people and pick at random in one half and use past replies in the other. Compare deposits across **everyone assigned to each half** over the same period, including people left off the lists. This tests whether changing the selection policy actually brings in more deposits.

Track results by period and keep a separate check on people with no prior campaign. The historical 20% list skipped that entire group, including 1,598 recorded sign-ups. No customer IDs are available to check for repeat appearances across periods.

[Five example list sizes](results/capacity.csv) · [All 100 list sizes](results/curve.csv) · [All 18 scores](results/segments.csv) · [Chart inputs and sample rows](results/walkthrough.json) · [Summary](results/summary.json)

## 5. Run the analysis

Python 3.10 or newer is sufficient. The code uses the standard library, including SQLite. No database server, notebook or package installation is needed.

```bash
git clone https://github.com/Syed-Lateef/bank-campaign-leakage.git
cd bank-campaign-leakage
python3 analyse.py
python3 -m unittest -v
```

The first run fetches the [public ZIP](https://archive.ics.uci.edu/static/public/222/bank+marketing.zip). To run offline, first put the unchanged ZIP at `data/source.zip`. The raw archive stays local.

| File | What to look for |
|---|---|
| [analyse.py](analyse.py) | Read and validate the data, handle tied scores, test 100 list sizes and repeat the test by period. |
| [segments.sql](segments.sql) | Count each group and calculate its score exclusively from earlier outcomes. |
| [figures.py](figures.py) | Build all six charts from the same calculations. |
| [test_analysis.py](test_analysis.py) | Flip later answers, replace durations, test ties and verify counts across the entire budget range. |

## Data credit

Moro, S., Rita, P., & Cortez, P. (2014). [Bank Marketing](https://doi.org/10.24432/C5K306), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The sample shows selected fields with added record numbers. The analysis, grouped tables and charts are derived from the public data. [Original study](https://doi.org/10.1016/j.dss.2014.03.001).
