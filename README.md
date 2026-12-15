# Can we trust a 60% conversion rate?

A bank can call one in five prospects. How many term-deposit subscriptions would a simple ranking have captured? I replayed the decision on historical records, then deliberately let the ranking see how long the call lasted.

![Expected conversion in a simulated 20% call budget](results/chart.svg)

## Decision

Use prior campaign outcome as a baseline for a prospective test. Exclude current-call duration from any list prepared before dialling. At this budget, the extra **16.40 percentage points** come from an evaluation that sees the future.

| Selection rule | Expected subscriptions out of 2,471 | Conversion | Share of all subscriptions captured |
| --- | ---: | ---: | ---: |
| Random selection | 606.70 | 24.55% | 20.00% |
| Prior campaign outcome | 1,077.99 | 43.63% | 35.53% |
| Prior outcome plus current call duration (leakage) | 1,483.23 | 60.03% | 48.89% |

The ranking changes with capacity. At 10%, the prior-only rule actually wins by 1.32 points. See [all five budgets](results/capacity.csv) before choosing a threshold.

## How the replay works

1. Use the full, date-ordered 41,188-row file inside the additional archive. Keep the first 28,831 rows for estimating rates and the last 12,357 for evaluation. Each row represents a campaign record.
2. In [SQL](segments.sql), group by previous campaign outcome. Repeat with five fixed duration bands. Rank groups by training conversion with one extra success and one extra failure to stabilise tiny groups.
3. Allocate the same number of calls to each strategy. If the last group exceeds capacity, take its expected subscriptions under random selection within the tie. This explains fractional counts. No holdout outcomes enter the rank.
4. Check that selecting everyone recovers all 3,034 holdout subscriptions. Inspect [segment counts](results/segments.csv) and [summary](results/summary.json).

**Limits.** The base rate moved from about 5.6% in training to 24.6% in evaluation. Only 50 training records had a previous success, compared with 1,323 later. The ordering is fragile. The file has no stable customer ID for a customer-level split. This historical comparison cannot establish incremental sales, profit or results at another bank.

## Reproduce

Run from the repository root with Python 3.10+ and SQLite (standard library only).

```sh
python3 analyse.py
git diff --exit-code -- results
```

The script downloads the UCI archive, checks its SHA-256, caches it under the ignored data directory and rebuilds the CSVs, JSON and SVG. For offline runs put the original ZIP at `data/source.zip`.

## Source

Moro, S., Rita, P., & Cortez, P. (2014). [Bank Marketing](https://doi.org/10.24432/C5K306), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived results use only this public Portuguese campaign dataset.
