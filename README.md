# Marketing Campaign ROI & Spend Optimization

Weekly marketing-mix analysis: which channels earn their spend, and where
should the next unit of budget go?

**Tools:** Python (pandas, NumPy, matplotlib), SQL (SQLite), Power BI (build
guide + DAX included). No Docker needed.

> **Units warning:** every money value in this project is in the dataset's
> own units. The source does not label a currency, so nothing here is
> rupees or dollars. Do not convert.

## Business question

A business spends every week across 7 channels — Instagram, Google Ads, TV,
YouTube, Newspaper, Influencer and OTT — while competitors also spend and
different promotions run (BOGO, Coupons, Flash Sale, Normal). The questions:

1. What is the marginal return of each channel (extra sales per 1 extra unit
   of spend), after controlling for the other channels, competitor spend,
   holidays and promotion type?
2. Which channels are over- or under-funded relative to that return?
3. Which promotion type is associated with the strongest sales once spend
   is controlled for?
4. What would a modest budget shift be worth, under the model?

## Dataset

| Item | Detail |
|---|---|
| Source | Kaggle — "Marketing Mix Modelling (MMM) dataset" by `nafees2006` |
| URL | https://www.kaggle.com/datasets/nafees2006/mmm-dataset |
| Licence | CC0 Public Domain (safe to publish/redistribute) |
| File | `data/mmm_dataset.csv` (as downloaded, unedited) |
| Rows | 209 weekly rows, 3 Jan 2022 – 29 Dec 2025 |
| Columns | `date`, `holiday`, `sales_promotion`, `competitor_spend`, 7 channel spend columns, `sales` |
| Currency | Not labelled in the source — reported as "dataset units" |

This is a public teaching-style dataset, not data from a real employer. No
company, campaign names or customer data are claimed anywhere in this
project.

## Data quality — the honest part

- **437 missing cells** in total. Each channel is missing in 50–80 of the
  209 weeks (Google Ads most: 80 weeks). Competitor spend is missing in 9
  weeks; sales in 3 weeks. See `outputs/data_quality.csv`.
- **Complete-case rows: 0.** Every single week is missing at least one
  channel, so "just drop rows with blanks" would delete the whole dataset.
  A filling assumption is unavoidable, so it is stated, tested and flagged
  rather than hidden.

### Cleaning decisions (and why)

| Decision | Reason |
|---|---|
| Missing channel spend → **0** ("channel not run that week") | The standard MMM reading of a blank flight week. Supported by the sensitivity check below. |
| Missing competitor spend → **median** | A competitor presumably keeps spending even when the value is unrecorded; 0 would be a stronger, less believable claim. |
| 3 weeks with missing sales → **dropped** from the regression | There is no outcome to explain. Regression n = **206 weeks**. |
| Dates parsed as DD-MM-YYYY | That is the file's format; parsing as MM-DD would silently corrupt dates. |

**Sensitivity check:** if channel blanks are median-filled instead of
zero-filled, model R² collapses from **0.5613 to 0.0796** and several
coefficients flip sign (see `outputs/sensitivity_check.csv`). That does not
*prove* blanks mean "not run", but it is strong evidence the zero-fill
reading matches how this data behaves. The assumption is still
load-bearing and is listed under Limitations.

## Method

Ordinary least squares (OLS) regression, fit with NumPy `lstsq`:

```
sales ~ Instagram + Google Ads + TV + YouTube + Newspaper + Influencer + OTT
        + competitor spend + holiday flag + promotion dummies (BOGO = baseline)
```

- Each channel coefficient = marginal sales per 1 extra unit of spend on
  that channel, holding everything else constant.
- Standard errors, t-statistics and approximate 95% confidence intervals
  (coefficient ± 1.96 × SE) are computed in `analysis.py` and saved to
  `outputs/regression_coefficients.csv`. No scikit-learn needed.
- SQL checks (`sql/queries.sql`, 10 queries) run against the raw CSV loaded
  into in-memory SQLite by `analysis.py` — row counts, missing values,
  spend shares, promotion/yearly summaries. Results:
  `outputs/sql_check_results.csv`.
- A reallocation scenario shifts budget between channels using the
  coefficients. It is linear-model arithmetic, labelled as illustrative.

## Headline findings

All numbers below are produced by `python analysis.py` and match
`outputs/kpi_summary.json` exactly.

- **Scale:** 206 model weeks, total sales **477,902,161** dataset units,
  total channel spend **51,501,440**. Overall sales/spend is **9.28x** —
  this is **not** a channel ROI and must not be quoted as return on media:
  most sales are baseline (model intercept ≈ **1,469,956/week** before any
  channel effect).
- **Model fit:** R² = **0.5613**, adjusted R² = **0.5341**,
  RMSE = **289,227**, MAE = **211,682** (weekly sales average ≈ 2.32M, so
  typical error is roughly 9–12% of a week's sales).

### Marginal return by channel

| Channel | Spend share* | Marginal sales per 1 unit spend | t-stat | Reading |
|---|---:|---:|---:|---|
| Instagram | 21.88% | **7.04x** | 10.03 | Strongest reliable return |
| Influencer | 9.00% | **6.01x** | 4.56 | Strong, small share — headroom |
| OTT | 17.56% | **5.63x** | 7.07 | Strong |
| Google Ads | 23.00% | **5.57x** | 11.63 | Strong, biggest spender |
| TV | 15.05% | **3.45x** | 3.85 | Weakest-but-one |
| YouTube | 11.46% | **3.01x** | 3.12 | Weakest reliable return |
| Newspaper | 2.05% | 24.68x | 4.07 | **UNRELIABLE — see below** |

\* Share of total channel spend across all 209 weeks (52,280,680 units).
Full detail in `outputs/channel_summary.csv`.

![Marginal return by channel](images/02_marginal_return_by_channel.png)

**The newspaper trap:** newspaper's 24.68x coefficient looks like the best
channel by far, but newspaper is only **2.05% of total spend**
(1,069,650 of 52,280,680 units) with a wide confidence interval
(approx. 12.78x–36.57x). The estimate sits on a tiny base and would almost
certainly not survive a large budget increase (saturation alone would kill
it). It is flagged in every output and **excluded from the
recommendation**. Reporting it as the top channel would be the single
easiest way to mislead with this dataset.

### Other effects

- **Competitor spend:** coefficient **−1.75** (t = −2.77). Higher competitor
  spend is associated with lower sales, as expected.
- **Promotions vs BOGO baseline** (spend controlled): Coupons
  **−41,560/week**, Normal **−93,173/week**, Flash Sale **−127,157/week**.
  BOGO has the strongest point estimate, **but** all three confidence
  intervals cross zero (t = −0.72, −1.67, −1.41), so this ranking is
  suggestive, not statistically conclusive. Note the raw averages tell a
  slightly different story (Coupons weeks average 2,392,405 vs BOGO
  2,377,369) — raw averages don't control for how much was spent in those
  weeks; the regression does. This is a controlled *observational*
  comparison, **not** a randomised A/B test.
- **Holiday flag:** coefficient −26,294/week, t = −0.29 — no reliable
  holiday effect in this data (only 12 holiday weeks).

![Promotion effect vs BOGO](images/04_promotion_effect_vs_bogo.png)

### Reallocation scenario (illustrative)

Shift **10% of TV + YouTube spend** (the two weakest reliable channels;
1,363,197 units over the 206 model weeks), split equally across Instagram,
Google Ads and OTT:

- Modelled sales change: **+3,847,289 units over the period**
  (≈ **+18,676/week** average) at zero extra total budget.
- Detail: `outputs/reallocation_scenario.csv`.
- This assumes coefficients stay constant after the shift — no saturation,
  no diminishing returns, no competitor reaction. Treat it as a sizing
  estimate for a test, not a promise.

## Recommendations

1. **Test a phased shift, don't flip the budget overnight.** Move ~10% of
   TV/YouTube spend into Instagram, Google Ads and OTT over one quarter and
   compare sales against the model's prediction. The model says ≈ +18,676
   units/week; reality gets a vote.
2. **Give Influencer a controlled increase.** 6.01x return on only 9.00% of
   spend suggests headroom, but its confidence interval is wide
   (3.42x–8.59x) — scale gradually and re-measure.
3. **Do not chase the newspaper number.** Keep newspaper at maintenance
   level. If leadership wants proof, run a small, deliberate spend
   increase in a few regions/weeks first and measure — don't reallocate on
   a 2%-of-spend coefficient.
4. **Prefer BOGO mechanics, but verify.** BOGO leads on point estimate
   after controlling for spend, yet the promotion differences are not
   statistically conclusive. A proper randomised promotion test is the
   next step before committing a calendar to it.
5. **Watch competitor spend.** The −1.75 coefficient means heavy competitor
   weeks drag sales; plan defensive spend/promotion timing around known
   competitor pushes instead of reacting after.
6. **Fix the data pipeline.** 437 missing cells and 0 complete weeks is the
   real operational finding: log "channel not run" as an explicit 0 and
   record competitor spend every week, so the next analysis doesn't rest
   on a filling assumption.

## Limitations

- **Zero-fill assumption is load-bearing.** If blanks actually mean
  "spend happened but wasn't recorded", every coefficient is biased. The
  sensitivity check supports zero-fill; it cannot prove it.
- **Observational data.** Channels weren't randomised; spend may rise in
  weeks the business already expected high sales (reverse causality /
  endogeneity). Coefficients are associations with controls, not proven
  causal effects.
- **Linear model.** No saturation/diminishing returns, no adstock
  (carry-over) effects, no channel interactions. Real MMM would add those.
- **No conversions, customers or revenue margin** in the dataset — so no
  CAC, no conversion rate, no profit ROI, and no randomised A/B test can
  come from this data. Anyone claiming those from this file is inventing
  them.
- **Currency unknown.** All values are dataset units.
- **Promotion and holiday effects are imprecise** (wide intervals, few
  Flash Sale/holiday weeks).
- R² of 0.56 means ~44% of weekly sales variation is driven by things not
  in this dataset (price, stock, seasonality beyond the holiday flag,
  weather, etc.).

## How to run

Windows 11, no Docker — see `RUN_ON_WINDOWS.md` for exact copy-paste
commands. Short version:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python analysis.py
```

This regenerates everything in `outputs/` and `images/` deterministically
(no randomness in the script).

## Repo structure

```
marketing-campaign-roi/
├── README.md                  <- this file
├── RESEARCH_NOTE.md           <- pre-build dataset validation notes
├── RUN_ON_WINDOWS.md          <- exact Windows 11 commands
├── INTERVIEW_QA.md            <- 12 interview questions + short answers
├── analysis.py                <- full pipeline (cleaning, OLS, SQL checks, charts)
├── requirements.txt
├── data/
│   └── mmm_dataset.csv        <- raw CC0 dataset, unedited
├── sql/
│   └── queries.sql            <- 10 SQLite queries (run by analysis.py)
├── outputs/
│   ├── kpi_summary.json       <- headline numbers, machine-readable
│   ├── channel_summary.csv
│   ├── regression_coefficients.csv
│   ├── promotion_summary.csv
│   ├── yearly_summary.csv
│   ├── weekly_model_output.csv
│   ├── reallocation_scenario.csv
│   ├── sensitivity_check.csv
│   ├── data_quality.csv
│   └── sql_check_results.csv
├── images/                    <- 5 charts (PNG)
└── powerbi/
    ├── DAX_MEASURES.md        <- copy-paste DAX measures
    └── PBIX_BUILD_GUIDE.md    <- step-by-step dashboard build (no fake .pbix)
```

## Skills demonstrated

SQL (SQLite: aggregation, `UNION ALL` unpivot, `CASE` missing-value counts,
`COALESCE`), Python (pandas cleaning, NumPy OLS with standard errors,
matplotlib), marketing-mix modelling basics, sensitivity analysis, Power BI
(DAX measures + dashboard design), and honest reporting of uncertainty.
