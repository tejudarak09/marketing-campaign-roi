# Power BI Dashboard Build Guide

Build the dashboard yourself in **Power BI Desktop** (free download from
Microsoft, Windows 11). There is no `.pbix` file in this repo on purpose —
building it step by step is how you learn to explain it in an interview.
Time needed: about 30–45 minutes.

Before you start: run `python analysis.py` once (see `RUN_ON_WINDOWS.md`)
so `outputs\` contains fresh CSVs.

## Step 1 — Import the data

1. Open Power BI Desktop → **Get data → Text/CSV**.
2. Import these four files one at a time from the project's `outputs\`
   folder, clicking **Load** each time:
   - `weekly_model_output.csv`
   - `channel_summary.csv`
   - `regression_coefficients.csv`
   - `promotion_summary.csv`
3. Rename the tables in the **Data** pane (right-click → Rename) to:
   `weekly`, `channel_summary`, `coefficients`, `promotion_summary`.
4. Check types: in `weekly`, `date` must be **Date** type. If it imported
   as text, select the column → **Column tools → Data type → Date**.

No relationships are needed — each page visual uses one table, and the
slicers below filter `weekly` only. (If Power BI auto-creates
relationships, delete them in **Model view** to avoid surprise filtering.)

## Step 2 — Add the DAX measures

Open `DAX_MEASURES.md` (same folder) and create each measure:
**Modeling → New measure**, paste the DAX, press Enter. Create at minimum:
`Total Sales`, `Total Channel Spend`, `Weeks`, `Avg Weekly Sales`,
`Sales per Spend (NOT ROI)`, `Model RMSE`, and the 7 channel spend
measures. Also add the `Year` calculated column on `weekly`.

## Step 3 — Page 1: "Overview"

1. Rename the page tab to `Overview`.
2. Add 4 **Card** visuals across the top: `Total Sales`,
   `Total Channel Spend`, `Avg Weekly Sales`, `Weeks`.
   Expected values: 477,902,161 · 51,501,440 · ≈2,319,914 · 206.
   If your cards show different numbers, the wrong file was imported.
3. Add a **Line chart**: X-axis = `weekly[date]`, Y-axis = `Total Sales`
   measure… wait — a measure over a date axis sums per week, which is what
   we want (one row per week). Title: "Weekly sales".
4. Add a second **Line chart**: X = `weekly[date]`,
   Y = `Total Channel Spend`. Title: "Weekly total channel spend".
5. Add **Slicers**: `weekly[Year]` and `weekly[sales_promotion]`.
6. Add a **Text box** at the bottom:
   *"All values in dataset units (currency not labelled in source).
   Sales/spend is not ROI — most sales are baseline."*

## Step 4 — Page 2: "Channel Returns"

1. New page, rename to `Channel Returns`.
2. **Bar chart** (spend share): Y-axis = `channel_summary[channel]`,
   X-axis = `channel_summary[spend_share_pct]`. Sort descending.
   Title: "Spend share by channel (%) — all 209 weeks".
3. **Bar chart** (marginal return): Y-axis = `channel_summary[channel]`,
   X-axis = `channel_summary[marginal_sales_per_unit_spend]`.
   Title: "Marginal sales per 1 unit spend (OLS)".
4. Format the Newspaper bar differently so nobody misreads it: select the
   chart → **Format → Bars → Apply settings to: Newspaper** → set fill to
   orange/amber. Add a text box next to it:
   *"Newspaper 24.68x is UNRELIABLE (only 2.05% of spend) — excluded from
   the recommendation."*
5. **Table** visual: `channel`, `total_spend`, `spend_share_pct`,
   `marginal_sales_per_unit_spend`, `t_stat` from `channel_summary`.

## Step 5 — Page 3: "Promotions & Model"

1. New page, rename to `Promotions & Model`.
2. **Column chart**: X = `promotion_summary[promotion]`,
   Y = `promotion_summary[adjusted_effect_vs_bogo]`.
   Title: "Promotion effect vs BOGO, spend controlled (observational,
   not an A/B test)". BOGO will show 0 — that is correct, it is the
   baseline.
3. **Scatter chart** (actual vs predicted): X = `weekly[sales]`,
   Y = `weekly[predicted_sales]`, one point per week (add `weekly[date]`
   to **Details**). Title: "Actual vs predicted weekly sales (R² = 0.56)".
4. **Cards**: `Model RMSE` (≈289,227) and `Avg Absolute Error`
   (≈211,682).
5. Text box: *"Promotion differences are suggestive, not statistically
   conclusive (confidence intervals cross zero). See README."*

## Step 6 — Polish and save

1. **View → Themes**: pick a clean theme; keep one accent colour.
2. Check every visual has a plain-English title and axis labels.
3. **File → Save as** → `marketing-campaign-roi-dashboard.pbix` inside the
   project's `powerbi\` folder.
4. Click through the slicers on Page 1 (e.g. Year = 2024) and confirm the
   cards and lines update. Then clear the slicers.

## Interview tip

Be ready to explain, without opening the file: why newspaper is orange,
why "Sales per Spend" is labelled NOT ROI, and why the promotion chart
says "not an A/B test". Those three honesty calls are the strongest part
of this dashboard.
