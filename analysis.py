"""
Marketing Campaign ROI & Spend Optimization
===========================================
Weekly marketing-mix analysis (OLS regression) on the CC0 Kaggle dataset
"Marketing Mix Modelling (MMM) dataset" (nafees2006/mmm-dataset).

Run:  python analysis.py
Needs only pandas, numpy, matplotlib (see requirements.txt). No Docker.
Deterministic: no randomness anywhere in this script.

Honesty notes baked into the method (also in README.md):
- Missing channel spend is filled with 0 = "channel not run that week".
  This is an assumption, and it is load-bearing: every one of the 209
  weeks is missing at least one channel, so complete-case analysis is
  impossible (0 complete rows).
- Missing competitor spend is filled with its median (a competitor is
  assumed to be spending even when the value is unrecorded; 0 would be
  a stronger and less believable claim).
- Weeks with missing sales (3) are dropped from the regression.
- Newspaper's coefficient is flagged unreliable (tiny spend base) and
  excluded from the reallocation recommendation.
- All money values are in the dataset's own units. The dataset does not
  label a currency, so nothing here is rupees or dollars.
- There are no conversions / customer counts in this dataset, so there
  is no CAC and no randomised A/B test in this project.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless-safe on Windows and Linux
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "mmm_dataset.csv"
OUTPUTS = ROOT / "outputs"
IMAGES = ROOT / "images"
SQL_FILE = ROOT / "sql" / "queries.sql"

# column name -> display name
CHANNELS = {
    "instagram_spend": "Instagram",
    "google_ads_spend": "Google Ads",
    "tv_spend": "TV",
    "youtube_spend": "YouTube",
    "newspaper_spend": "Newspaper",
    "influencer_spend": "Influencer",
    "ott_spend": "OTT",
}
PROMOTIONS = ["BOGO", "Coupons", "Flash Sale", "Normal"]  # BOGO = baseline


# ----------------------------------------------------------------------
# Load + clean
# ----------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")  # file has a BOM
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    return df.sort_values("date").reset_index(drop=True)


def model_frame(df: pd.DataFrame, channel_fill: str = "zero") -> pd.DataFrame:
    """Weeks with a sales value; channel blanks filled per `channel_fill`."""
    d = df.dropna(subset=["sales"]).copy().reset_index(drop=True)
    for col in CHANNELS:
        if channel_fill == "zero":
            d[col] = d[col].fillna(0)
        elif channel_fill == "median":
            d[col] = d[col].fillna(d[col].median())
        else:
            raise ValueError(channel_fill)
    d["competitor_spend"] = d["competitor_spend"].fillna(
        d["competitor_spend"].median()
    )
    return d


def design_matrix(d: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=d.index)
    x["intercept"] = 1.0
    for col in CHANNELS:
        x[col] = d[col].astype(float)
    x["competitor_spend"] = d["competitor_spend"].astype(float)
    x["holiday"] = d["holiday"].astype(float)
    for promo in PROMOTIONS[1:]:  # BOGO is the baseline category
        x[f"promo_{promo}"] = (d["sales_promotion"] == promo).astype(float)
    return x


def ols(x: pd.DataFrame, y: np.ndarray) -> dict:
    """Ordinary least squares via numpy lstsq, with standard errors."""
    xm = x.to_numpy(dtype=float)
    beta, *_ = np.linalg.lstsq(xm, y, rcond=None)
    pred = xm @ beta
    resid = y - pred
    n, k = xm.shape
    dof = n - k
    sigma2 = float((resid**2).sum() / dof)
    cov = sigma2 * np.linalg.inv(xm.T @ xm)
    se = np.sqrt(np.diag(cov))
    ss_res = float((resid**2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot
    adj_r2 = 1 - (1 - r2) * (n - 1) / dof
    return {
        "terms": list(x.columns),
        "beta": beta,
        "se": se,
        "t": beta / se,
        "pred": pred,
        "resid": resid,
        "n": n,
        "k": k,
        "r2": r2,
        "adj_r2": adj_r2,
        "rmse": float(np.sqrt((resid**2).mean())),
        "mae": float(np.abs(resid).mean()),
    }


# ----------------------------------------------------------------------
# SQL checks (SQLite, in-memory; raw nulls preserved)
# ----------------------------------------------------------------------
def run_sql_checks(df: pd.DataFrame) -> pd.DataFrame:
    sql_text = SQL_FILE.read_text(encoding="utf-8")
    # Split into statements; keep the leading "-- Qn: title" comment with each.
    # Ignore semicolons inside comment lines when splitting statements.
    sql_text = "\n".join(
        line.replace(";", ",") if line.strip().startswith("--") else line
        for line in sql_text.splitlines())
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    conn = sqlite3.connect(":memory:")
    rows = []
    try:
        for stmt in statements:
            code = "\n".join(
                line for line in stmt.splitlines()
                if not line.strip().startswith("--")
            ).strip()
            if not code:
                continue
            title = "statement"
            for line in stmt.splitlines():
                if line.strip().startswith("-- Q"):
                    title = line.strip().lstrip("- ").strip()
                    break
            if code.upper().startswith("CREATE TABLE"):
                conn.execute(code)
                # Load raw rows (ISO dates for sorting; nulls stay null).
                load = df.copy()
                load["date"] = load["date"].dt.strftime("%Y-%m-%d")
                cols = [
                    "date", "holiday", "sales_promotion", "competitor_spend",
                    *CHANNELS.keys(), "sales",
                ]
                placeholders = ", ".join("?" * len(cols))
                conn.executemany(
                    f"INSERT INTO weekly_marketing ({', '.join(cols)}) "
                    f"VALUES ({placeholders})",
                    load[cols].where(pd.notnull(load[cols]), None).values.tolist(),
                )
                rows.append({"query": "schema + load", "rows_returned": len(load),
                             "first_row": f"loaded {len(load)} raw rows"})
                continue
            cur = conn.execute(code)
            fetched = cur.fetchall()
            rows.append({
                "query": title,
                "rows_returned": len(fetched),
                "first_row": " | ".join(str(v) for v in fetched[0]) if fetched else "",
            })
    finally:
        conn.close()
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------
def save(fig: plt.Figure, name: str) -> None:
    fig.tight_layout()
    fig.savefig(IMAGES / name, dpi=150)
    plt.close(fig)
    print(f"  images/{name}")


def charts(df, d, channel_summary, coef, promo_adj) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12,
                         "axes.titleweight": "bold"})

    # 1) Spend share by channel
    cs = channel_summary.sort_values("spend_share_pct")
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.barh(cs["channel"], cs["spend_share_pct"], color="#2563eb")
    for i, v in enumerate(cs["spend_share_pct"]):
        ax.text(v + 0.4, i, f"{v:.1f}%", va="center")
    ax.set_xlabel("Share of total channel spend (%)")
    ax.set_title("Where the money went: spend share by channel (209 weeks)")
    ax.set_xlim(0, cs["spend_share_pct"].max() * 1.18)
    save(fig, "01_spend_share_by_channel.png")

    # 2) Marginal return per channel (newspaper flagged, not hidden)
    ch_coef = coef[coef["term"].isin(CHANNELS)].copy()
    ch_coef["channel"] = ch_coef["term"].map(CHANNELS)
    ch_coef = ch_coef.sort_values("coefficient")
    colours = ["#f59e0b" if c == "Newspaper" else "#0f766e"
               for c in ch_coef["channel"]]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.barh(ch_coef["channel"], ch_coef["coefficient"], color=colours,
            xerr=1.96 * ch_coef["std_error"], error_kw={"capsize": 3})
    for i, (v, se) in enumerate(zip(ch_coef["coefficient"],
                                     ch_coef["std_error"])):
        ax.text(v + 1.96 * se + 0.5, i, f"{v:.2f}x", va="center")
    ax.set_xlabel("Marginal sales per 1 unit of spend (OLS coefficient, 95% CI)")
    ax.set_title("Marginal return by channel — newspaper flagged unreliable\n"
                 "(only ~2% of spend; excluded from the recommendation)")
    ax.set_xlim(0, (ch_coef["coefficient"]
                    + 1.96 * ch_coef["std_error"]).max() * 1.18)
    save(fig, "02_marginal_return_by_channel.png")

    # 3) Weekly sales and total channel spend over time (4-week rolling mean)
    trend = d.copy()
    trend["total_spend"] = trend[list(CHANNELS)].sum(axis=1)
    trend["sales_roll"] = trend["sales"].rolling(4, min_periods=1).mean()
    trend["spend_roll"] = trend["total_spend"].rolling(4, min_periods=1).mean()
    fig, ax1 = plt.subplots(figsize=(9, 4.6))
    ax1.plot(trend["date"], trend["sales_roll"] / 1e6, color="#2563eb",
             label="Sales (4-week avg, millions of dataset units)")
    ax1.set_ylabel("Sales (millions)")
    ax2 = ax1.twinx()
    ax2.plot(trend["date"], trend["spend_roll"] / 1e3, color="#dc2626",
             label="Total channel spend (4-week avg, thousands)")
    ax2.set_ylabel("Total channel spend (thousands)")
    ax1.set_title("Weekly sales vs total channel spend, Jan 2022 – Dec 2025")
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [ln.get_label() for ln in lines], loc="upper left",
               fontsize=8, framealpha=0.9)
    save(fig, "03_sales_and_spend_trend.png")

    # 4) Promotion effect vs BOGO, spend controlled (observational, not A/B)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    colours = ["#0f766e" if v >= 0 else "#dc2626"
               for v in promo_adj["adjusted_effect_vs_bogo"]]
    ax.bar(promo_adj["promotion"], promo_adj["adjusted_effect_vs_bogo"] / 1e3,
           color=colours,
           yerr=1.96 * promo_adj["std_error"] / 1e3,
           error_kw={"capsize": 3})
    ax.axhline(0, color="black", linewidth=0.8)
    for i, v in enumerate(promo_adj["adjusted_effect_vs_bogo"] / 1e3):
        ax.text(i, v + (4 if v >= 0 else -9), f"{v:,.0f}k", ha="center")
    ax.set_ylabel("Adjusted weekly sales vs BOGO (thousands of units)")
    ax.set_title("Promotion effect vs BOGO baseline, spend controlled\n"
                 "(observational comparison — not a randomised A/B test)")
    save(fig, "04_promotion_effect_vs_bogo.png")

    # 5) Actual vs predicted sales
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    ax.scatter(d["sales"] / 1e6, d["predicted_sales"] / 1e6, s=18,
               color="#2563eb", alpha=0.65)
    lims = [min(d["sales"].min(), d["predicted_sales"].min()) / 1e6,
            max(d["sales"].max(), d["predicted_sales"].max()) / 1e6]
    ax.plot(lims, lims, color="#dc2626", linestyle="--", label="Perfect fit")
    ax.set_xlabel("Actual weekly sales (millions)")
    ax.set_ylabel("Predicted weekly sales (millions)")
    ax.set_title("OLS model: actual vs predicted weekly sales")
    ax.legend()
    save(fig, "05_actual_vs_predicted.png")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main() -> None:
    OUTPUTS.mkdir(exist_ok=True)
    IMAGES.mkdir(exist_ok=True)
    df = load_data()
    print(f"Loaded {len(df)} weekly rows, "
          f"{df['date'].min().date()} to {df['date'].max().date()}")

    # --- data quality -------------------------------------------------
    quality = pd.DataFrame({
        "column": df.columns,
        "missing_cells": [int(df[c].isna().sum()) for c in df.columns],
        "missing_pct": [round(100 * df[c].isna().mean(), 2) for c in df.columns],
    })
    quality.to_csv(OUTPUTS / "data_quality.csv", index=False)
    complete_rows = int(df.dropna().shape[0])

    # --- channel summary (raw totals; blanks contribute 0 to the sum) -
    total_spend_all = float(df[list(CHANNELS)].sum().sum())
    channel_summary = pd.DataFrame([{
        "channel": name,
        "column": col,
        "weeks_with_spend_recorded": int(df[col].notna().sum()),
        "weeks_missing": int(df[col].isna().sum()),
        "total_spend": float(df[col].sum()),
        "spend_share_pct": round(100 * df[col].sum() / total_spend_all, 2),
        "avg_spend_when_recorded": round(float(df[col].mean()), 2),
        "median_spend_when_recorded": float(df[col].median()),
        "max_weekly_spend": float(df[col].max()),
    } for col, name in CHANNELS.items()]).sort_values(
        "total_spend", ascending=False).reset_index(drop=True)

    # --- regression ---------------------------------------------------
    d = model_frame(df, "zero")
    x = design_matrix(d)
    y = d["sales"].to_numpy(dtype=float)
    fit = ols(x, y)
    d["predicted_sales"] = fit["pred"]
    d["residual"] = fit["resid"]

    labels = {**CHANNELS, "intercept": "Intercept (baseline sales/week)",
              "competitor_spend": "Competitor spend", "holiday": "Holiday flag",
              "promo_Coupons": "Promotion: Coupons (vs BOGO)",
              "promo_Flash Sale": "Promotion: Flash Sale (vs BOGO)",
              "promo_Normal": "Promotion: Normal (vs BOGO)"}
    coef = pd.DataFrame({
        "term": fit["terms"],
        "label": [labels.get(t, t) for t in fit["terms"]],
        "coefficient": np.round(fit["beta"], 4),
        "std_error": np.round(fit["se"], 4),
        "t_stat": np.round(fit["t"], 3),
        "ci95_low_approx": np.round(fit["beta"] - 1.96 * fit["se"], 4),
        "ci95_high_approx": np.round(fit["beta"] + 1.96 * fit["se"], 4),
    })
    coef["reliability_note"] = np.where(
        coef["term"] == "newspaper_spend",
        "UNRELIABLE: tiny spend base (~2% of spend); excluded from recommendation",
        "")
    coef.to_csv(OUTPUTS / "regression_coefficients.csv", index=False)

    channel_summary = channel_summary.merge(
        coef[coef["term"].isin(CHANNELS)][["term", "coefficient", "std_error",
                                           "t_stat"]]
        .rename(columns={"term": "column",
                         "coefficient": "marginal_sales_per_unit_spend"}),
        on="column", how="left")
    channel_summary.to_csv(OUTPUTS / "channel_summary.csv", index=False)

    # --- sensitivity: what if blanks were median-filled instead? ------
    d_alt = model_frame(df, "median")
    fit_alt = ols(design_matrix(d_alt), d_alt["sales"].to_numpy(dtype=float))
    sensitivity = pd.DataFrame({
        "term": fit["terms"],
        "coef_zero_fill_main_model": np.round(fit["beta"], 4),
        "coef_median_fill_alternative": np.round(fit_alt["beta"], 4),
    })
    sensitivity.to_csv(OUTPUTS / "sensitivity_check.csv", index=False)

    # --- promotion summary: raw means + adjusted effects --------------
    promo_raw = (df.groupby("sales_promotion")
                   .agg(weeks=("date", "count"),
                        weeks_with_sales=("sales", "count"),
                        avg_weekly_sales=("sales", "mean"),
                        median_weekly_sales=("sales", "median"),
                        total_sales=("sales", "sum"))
                   .reindex(PROMOTIONS).reset_index()
                   .rename(columns={"sales_promotion": "promotion"}))
    promo_adj = pd.DataFrame({
        "promotion": PROMOTIONS,
        "adjusted_effect_vs_bogo": [0.0] + [
            float(coef.loc[coef["term"] == f"promo_{p}", "coefficient"].iloc[0])
            for p in PROMOTIONS[1:]],
        "std_error": [0.0] + [
            float(coef.loc[coef["term"] == f"promo_{p}", "std_error"].iloc[0])
            for p in PROMOTIONS[1:]],
    })
    promo_summary = promo_raw.merge(promo_adj, on="promotion")
    promo_summary["avg_weekly_sales"] = promo_summary["avg_weekly_sales"].round(2)
    promo_summary.to_csv(OUTPUTS / "promotion_summary.csv", index=False)

    # --- yearly summary ------------------------------------------------
    yearly = df.copy()
    yearly["year"] = yearly["date"].dt.year
    yearly["total_channel_spend"] = yearly[list(CHANNELS)].sum(axis=1, skipna=True)
    yearly_summary = (yearly.groupby("year")
                      .agg(weeks=("date", "count"),
                           weeks_with_sales=("sales", "count"),
                           total_sales=("sales", "sum"),
                           avg_weekly_sales=("sales", "mean"),
                           total_channel_spend=("total_channel_spend", "sum"))
                      .reset_index())
    yearly_summary["avg_weekly_sales"] = yearly_summary["avg_weekly_sales"].round(2)
    yearly_summary.to_csv(OUTPUTS / "yearly_summary.csv", index=False)

    # --- weekly model output -------------------------------------------
    weekly_out = d[["date", "sales_promotion", "holiday", *CHANNELS.keys(),
                    "competitor_spend", "sales", "predicted_sales",
                    "residual"]].copy()
    weekly_out["date"] = weekly_out["date"].dt.strftime("%Y-%m-%d")
    weekly_out.to_csv(OUTPUTS / "weekly_model_output.csv", index=False)

    # --- reallocation scenario (illustrative, linear model) -----------
    # Shift 10% of TV + YouTube spend (the two lowest reliable returns),
    # split equally across Instagram, Google Ads and OTT. Newspaper is
    # deliberately NOT a destination despite its headline coefficient.
    coef_map = dict(zip(coef["term"], coef["coefficient"]))
    # Based on the 206 model weeks so the scenario period matches the model.
    shift_from = {"tv_spend": 0.10 * float(d["tv_spend"].sum()),
                  "youtube_spend": 0.10 * float(d["youtube_spend"].sum())}
    shift_total = sum(shift_from.values())
    destinations = ["instagram_spend", "google_ads_spend", "ott_spend"]
    lost = sum(amount * coef_map[col] for col, amount in shift_from.items())
    gained = sum((shift_total / len(destinations)) * coef_map[col]
                 for col in destinations)
    scenario = pd.DataFrame([
        {"action": f"Reduce {CHANNELS[c]} spend by 10%",
         "spend_change": -round(a, 2),
         "marginal_sales_per_unit": coef_map[c],
         "modelled_sales_change": -round(a * coef_map[c], 2)}
        for c, a in shift_from.items()
    ] + [
        {"action": f"Add one-third of shifted budget to {CHANNELS[c]}",
         "spend_change": round(shift_total / len(destinations), 2),
         "marginal_sales_per_unit": coef_map[c],
         "modelled_sales_change": round(
             shift_total / len(destinations) * coef_map[c], 2)}
        for c in destinations
    ])
    scenario.to_csv(OUTPUTS / "reallocation_scenario.csv", index=False)
    modelled_gain = gained - lost

    # --- SQL checks -----------------------------------------------------
    sql_results = run_sql_checks(df)
    sql_results.to_csv(OUTPUTS / "sql_check_results.csv", index=False)
    print(f"SQL checks: {len(sql_results)} statements executed OK")

    # --- KPI summary ----------------------------------------------------
    total_sales = float(d["sales"].sum())
    total_spend_model = float(d[list(CHANNELS)].sum().sum())
    reliable = coef[coef["term"].isin(CHANNELS)
                    & (coef["term"] != "newspaper_spend")]
    kpi = {
        "dataset": "Kaggle nafees2006/mmm-dataset (CC0 Public Domain)",
        "dataset_url": "https://www.kaggle.com/datasets/nafees2006/mmm-dataset",
        "currency_note": "Dataset units only; currency not labelled in source",
        "weeks_total": int(len(df)),
        "date_start": str(df["date"].min().date()),
        "date_end": str(df["date"].max().date()),
        "weeks_in_regression": int(fit["n"]),
        "weeks_dropped_missing_sales": int(df["sales"].isna().sum()),
        "complete_case_rows": complete_rows,
        "missing_cells_total": int(df.isna().sum().sum()),
        "channels": list(CHANNELS.values()),
        "total_sales_model_weeks": total_sales,
        "total_channel_spend_model_weeks": total_spend_model,
        "overall_sales_per_spend_not_roi": round(total_sales / total_spend_model, 4),
        "baseline_intercept_per_week": round(float(coef_map["intercept"]), 2),
        "r_squared": round(fit["r2"], 4),
        "adjusted_r_squared": round(fit["adj_r2"], 4),
        "rmse": round(fit["rmse"], 2),
        "mae": round(fit["mae"], 2),
        "marginal_sales_per_unit_spend": {
            CHANNELS[c]: round(float(coef_map[c]), 4) for c in CHANNELS},
        "spend_share_pct": {
            row.channel: row.spend_share_pct
            for row in channel_summary.itertuples()},
        "best_reliable_channel": CHANNELS[
            reliable.loc[reliable["coefficient"].idxmax(), "term"]],
        "lowest_reliable_channels": [
            CHANNELS[t] for t in
            reliable.nsmallest(2, "coefficient")["term"]],
        "newspaper_coefficient_flagged_unreliable": round(
            float(coef_map["newspaper_spend"]), 4),
        "competitor_spend_coefficient": round(
            float(coef_map["competitor_spend"]), 4),
        "holiday_coefficient": round(float(coef_map["holiday"]), 2),
        "promotion_effect_vs_bogo": {
            row.promotion: row.adjusted_effect_vs_bogo
            for row in promo_adj.itertuples()},
        "sensitivity_median_fill_r_squared": round(fit_alt["r2"], 4),
        "scenario_shift_10pct_tv_youtube": {
            "budget_shifted_total_period": round(shift_total, 2),
            "modelled_sales_gain_total_period": round(modelled_gain, 2),
            "modelled_sales_gain_per_week_avg": round(
                modelled_gain / fit["n"], 2),
            "note": "Illustrative linear-model arithmetic, not a guarantee; "
                    "assumes coefficients stay constant after the shift.",
        },
    }
    (OUTPUTS / "kpi_summary.json").write_text(
        json.dumps(kpi, indent=2), encoding="utf-8")

    charts(df, d, channel_summary, coef, promo_adj)

    print("\n=== Headline results (dataset units) ===")
    print(f"Weeks: {len(df)} total, {fit['n']} in regression, "
          f"complete-case rows: {complete_rows}")
    print(f"Total sales (model weeks): {total_sales:,.0f}")
    print(f"Total channel spend (model weeks): {total_spend_model:,.0f}")
    print(f"R-squared: {fit['r2']:.4f}  adjusted: {fit['adj_r2']:.4f}  "
          f"RMSE: {fit['rmse']:,.0f}")
    for col, name in CHANNELS.items():
        flag = "  <-- UNRELIABLE, excluded" if col == "newspaper_spend" else ""
        print(f"  {name:<12} {coef_map[col]:6.2f} sales per 1 spend{flag}")
    print(f"Scenario gain (shift 10% TV+YouTube): {modelled_gain:,.0f} "
          f"over the period (modelled, not guaranteed)")
    print("\nOutputs written to outputs/ and images/. Done.")


if __name__ == "__main__":
    main()
