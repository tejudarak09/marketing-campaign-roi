# Power BI DAX Measures — Marketing Campaign ROI & Spend Optimization

Copy-paste measures for the dashboard described in `PBIX_BUILD_GUIDE.md`.
There is no pre-built `.pbix` in this repo — you build it yourself in
Power BI Desktop (free, Windows) following the guide. That is deliberate:
a dashboard you built is one you can explain in an interview.

## Tables used (imported from this repo)

| Table name in Power BI | Source file | Notes |
|---|---|---|
| `weekly` | `outputs/weekly_model_output.csv` | 206 model weeks; channel blanks already zero-filled by `analysis.py`, dates ISO format |
| `channel_summary` | `outputs/channel_summary.csv` | One row per channel, with spend share + marginal return |
| `coefficients` | `outputs/regression_coefficients.csv` | All OLS terms with SE / t-stat / CI |
| `promotion_summary` | `outputs/promotion_summary.csv` | Raw + adjusted promotion effects |

All money values are **dataset units** (currency not labelled in the
source). Format measures as whole numbers, never as ₹ or $.

## Measures on `weekly`

Create each with **Modeling → New measure**, paste, press Enter.

```dax
Total Sales = SUM ( weekly[sales] )
```

```dax
Total Channel Spend =
SUM ( weekly[instagram_spend] )
    + SUM ( weekly[google_ads_spend] )
    + SUM ( weekly[tv_spend] )
    + SUM ( weekly[youtube_spend] )
    + SUM ( weekly[newspaper_spend] )
    + SUM ( weekly[influencer_spend] )
    + SUM ( weekly[ott_spend] )
```

```dax
Weeks = COUNTROWS ( weekly )
```

```dax
Avg Weekly Sales = DIVIDE ( [Total Sales], [Weeks] )
```

```dax
Avg Weekly Spend = DIVIDE ( [Total Channel Spend], [Weeks] )
```

Overall sales/spend — name it honestly, it is **not** ROI (most sales are
baseline; see README):

```dax
Sales per Spend (NOT ROI) =
DIVIDE ( [Total Sales], [Total Channel Spend] )
```

Model quality (predicted vs actual, from `analysis.py` output columns):

```dax
Avg Absolute Error =
AVERAGEX ( weekly, ABS ( weekly[residual] ) )
```

```dax
Model RMSE =
SQRT ( AVERAGEX ( weekly, weekly[residual] * weekly[residual] ) )
```

Per-channel spend measures (for the trend / share visuals):

```dax
Instagram Spend = SUM ( weekly[instagram_spend] )
```

```dax
Google Ads Spend = SUM ( weekly[google_ads_spend] )
```

```dax
TV Spend = SUM ( weekly[tv_spend] )
```

```dax
YouTube Spend = SUM ( weekly[youtube_spend] )
```

```dax
Newspaper Spend = SUM ( weekly[newspaper_spend] )
```

```dax
Influencer Spend = SUM ( weekly[influencer_spend] )
```

```dax
OTT Spend = SUM ( weekly[ott_spend] )
```

```dax
Competitor Spend = SUM ( weekly[competitor_spend] )
```

Spend share for one channel, e.g. Instagram (repeat per channel if needed):

```dax
Instagram Spend Share % =
DIVIDE ( [Instagram Spend], [Total Channel Spend] )
```

Format share measures as Percentage with 1 decimal.

## Measures on `channel_summary`

```dax
Channel Spend Share % =
DIVIDE (
    SUM ( channel_summary[total_spend] ),
    CALCULATE ( SUM ( channel_summary[total_spend] ), ALL ( channel_summary ) )
)
```

Best reliable channel return (newspaper excluded on purpose — its 24.68x
coefficient is unreliable, see README):

```dax
Best Reliable Marginal Return =
CALCULATE (
    MAX ( channel_summary[marginal_sales_per_unit_spend] ),
    channel_summary[channel] <> "Newspaper"
)
```

## Calculated column on `weekly` (optional, for slicers)

**Modeling → New column:**

```dax
Year = YEAR ( weekly[date] )
```

## Formatting checklist

- `Total Sales`, `Total Channel Spend`, channel spends: whole number,
  thousands separator, 0 decimals.
- `Sales per Spend (NOT ROI)`, marginal returns: number, 2 decimals.
- Share measures: percentage, 1 decimal.
- Add a text box on page 1: *"All values in dataset units (currency not
  labelled in source). Newspaper coefficient flagged unreliable and
  excluded from recommendations."*
