# If a bank can call only one in five customers, who should it call?

## 1. The problem

A bank wants customers to open a **term deposit**, a savings account where they leave money for a fixed period to earn interest. Imagine the team has 100 names on its list and time for just 20 calls.

**Can the team find more people who will say yes by looking at how customers responded to earlier offers?** To find out, I compared three ways of choosing those 20 names. One has a hidden flaw that makes it look much better on paper.

## 2. What's in the data?

The public [UCI Bank Marketing dataset](https://doi.org/10.24432/C5K306) contains records from a Portuguese bank. I used `bank-additional-full.csv`, which has **41,188 records** in date order from May 2008 to November 2010. A customer could receive more than one call during a campaign.

The file includes customer details, contact history and economic indicators. This comparison uses just three fields.

| Field | What it tells us | When we know it |
| --- | --- | --- |
| `poutcome` | Did a previous campaign succeed, fail or never take place for this customer? | Before calling |
| `duration` | Length of the most recent call, in seconds | After the call |
| `y` | Did the customer open the deposit? | Once the outcome is known |

## 3. How I used the data

I used the first 28,831 records to learn which groups said yes most often. Then I went through the remaining 12,357 records as if I were preparing a new call list. Each method got the same number of places.

1. **Pick at random.** This shows what to expect without using any customer history.
2. **Use previous responses.** Give priority to groups that were more likely to say yes in the earlier records.
3. **Also use call length.** Split those groups again by how long the current call lasted. This deliberately gives the ranking a clue the team would never have when choosing whom to call.

Imagine putting someone first because they spent ten minutes on the phone with you. You would have to call them first to learn that. Using a future fact to make a past decision is called **data leakage**.

For each list, I checked what share of the selected customers actually opened a deposit. This share is the **conversion rate**.

## 4. What the code does

[segments.sql](segments.sql) counts how often each group said yes in the earlier records. [analyse.py](analyse.py) fills the call list from the highest-ranked group down and compares the three methods at five different list sizes.

<details>
<summary>Run the analysis and see how ties are handled</summary>

With Python 3.10 or newer, run this from the project folder. No extra packages are needed.

```sh
python3 analyse.py
```

The script downloads and checks the public ZIP, saves it at `data/source.zip` and rebuilds the files in `results/`. To work offline, place the original ZIP there first.

To keep very small groups from getting extreme scores, the ranking adds one hypothetical yes and one hypothetical no to each group's earlier counts. If 100 people tie for the final 20 places, the calculation uses the average result of picking 20 at random from those 100. That's why the CSV includes fractional estimates.

</details>

## 5. What I found

The team could choose **2,471 names** from the 12,357 later records. A list based on previous responses would include about **1,078 people who signed up**. A random list of the same size would include about **607**.

| How the list was chosen | Expected sign-ups | Conversion rate |
| --- | ---: | ---: |
| Random selection | 607 | 24.55% |
| Previous campaign response | 1,078 | 43.63% |
| Previous response plus current call length | 1,483 | 60.03% |

![At one-in-five capacity, the estimate rises from 43.6% to 60% when the ranking sees call length.](results/chart.svg)

**Which result can the team use?** The 60.03% figure relies on information that arrives too late. I'd test the previous-response rule in a new campaign. Its 43.63% result describes this historical list. It cannot tell us how many extra deposits a new campaign would generate.

The mix of customers changed too. Only 50 earlier records showed a previous success, compared with 1,323 later. That’s another reason to try the rule on a fresh list.

[Compare all five call budgets](results/capacity.csv) · [Inspect group counts](results/segments.csv) · [View the calculation summary](results/summary.json)

## Data credit

Moro, S., Rita, P., & Cortez, P. (2014). [Bank Marketing](https://doi.org/10.24432/C5K306), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tables and chart are derived from the public records. [Original research paper](https://doi.org/10.1016/j.dss.2014.03.001).
