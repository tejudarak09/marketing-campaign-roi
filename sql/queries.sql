-- Marketing Campaign ROI & Spend Optimization — SQL checks (SQLite)
-- analysis.py creates this table in an in-memory SQLite database, loads
-- data/mmm_dataset.csv into it (dates converted to ISO YYYY-MM-DD for
-- sorting, missing values kept as NULL), then runs every query below and
-- saves the results to outputs/sql_check_results.csv.
-- Money values are in dataset units (currency not labelled in the source).

CREATE TABLE IF NOT EXISTS weekly_marketing (
    date              TEXT,
    holiday           INTEGER,
    sales_promotion   TEXT,
    competitor_spend  REAL,
    instagram_spend   REAL,
    google_ads_spend  REAL,
    tv_spend          REAL,
    youtube_spend     REAL,
    newspaper_spend   REAL,
    influencer_spend  REAL,
    ott_spend         REAL,
    sales             REAL
);

-- Q1: Row count and date range
SELECT COUNT(*) AS weeks, MIN(date) AS first_week, MAX(date) AS last_week
FROM weekly_marketing;

-- Q2: Missing values per column (why cleaning decisions matter here)
SELECT
    SUM(CASE WHEN sales IS NULL THEN 1 ELSE 0 END)            AS missing_sales,
    SUM(CASE WHEN competitor_spend IS NULL THEN 1 ELSE 0 END) AS missing_competitor,
    SUM(CASE WHEN instagram_spend IS NULL THEN 1 ELSE 0 END)  AS missing_instagram,
    SUM(CASE WHEN google_ads_spend IS NULL THEN 1 ELSE 0 END) AS missing_google_ads,
    SUM(CASE WHEN tv_spend IS NULL THEN 1 ELSE 0 END)         AS missing_tv,
    SUM(CASE WHEN youtube_spend IS NULL THEN 1 ELSE 0 END)    AS missing_youtube,
    SUM(CASE WHEN newspaper_spend IS NULL THEN 1 ELSE 0 END)  AS missing_newspaper,
    SUM(CASE WHEN influencer_spend IS NULL THEN 1 ELSE 0 END) AS missing_influencer,
    SUM(CASE WHEN ott_spend IS NULL THEN 1 ELSE 0 END)        AS missing_ott
FROM weekly_marketing;

-- Q3: Complete-case rows (expected 0: every week misses at least one channel)
SELECT COUNT(*) AS complete_case_rows
FROM weekly_marketing
WHERE competitor_spend IS NOT NULL
  AND instagram_spend IS NOT NULL AND google_ads_spend IS NOT NULL
  AND tv_spend IS NOT NULL AND youtube_spend IS NOT NULL
  AND newspaper_spend IS NOT NULL AND influencer_spend IS NOT NULL
  AND ott_spend IS NOT NULL AND sales IS NOT NULL;

-- Q4: Total spend and spend share by channel (unpivot with UNION ALL)
WITH channel_totals AS (
    SELECT 'Instagram'  AS channel, SUM(instagram_spend)  AS total_spend FROM weekly_marketing
    UNION ALL SELECT 'Google Ads', SUM(google_ads_spend) FROM weekly_marketing
    UNION ALL SELECT 'TV',         SUM(tv_spend)         FROM weekly_marketing
    UNION ALL SELECT 'YouTube',    SUM(youtube_spend)    FROM weekly_marketing
    UNION ALL SELECT 'Newspaper',  SUM(newspaper_spend)  FROM weekly_marketing
    UNION ALL SELECT 'Influencer', SUM(influencer_spend) FROM weekly_marketing
    UNION ALL SELECT 'OTT',        SUM(ott_spend)        FROM weekly_marketing
)
SELECT channel, total_spend,
       ROUND(100.0 * total_spend / (SELECT SUM(total_spend) FROM channel_totals), 2)
           AS spend_share_pct
FROM channel_totals
ORDER BY total_spend DESC;

-- Q5: Weeks each channel was recorded vs missing
SELECT
    COUNT(instagram_spend)  AS instagram_weeks_recorded,
    COUNT(google_ads_spend) AS google_ads_weeks_recorded,
    COUNT(tv_spend)         AS tv_weeks_recorded,
    COUNT(youtube_spend)    AS youtube_weeks_recorded,
    COUNT(newspaper_spend)  AS newspaper_weeks_recorded,
    COUNT(influencer_spend) AS influencer_weeks_recorded,
    COUNT(ott_spend)        AS ott_weeks_recorded
FROM weekly_marketing;

-- Q6: Sales by promotion type (raw averages, adjusted effects come from OLS)
SELECT sales_promotion,
       COUNT(*) AS weeks,
       COUNT(sales) AS weeks_with_sales,
       ROUND(AVG(sales), 2) AS avg_weekly_sales,
       SUM(sales) AS total_sales
FROM weekly_marketing
GROUP BY sales_promotion
ORDER BY avg_weekly_sales DESC;

-- Q7: Yearly sales and channel spend
SELECT substr(date, 1, 4) AS year,
       COUNT(*) AS weeks,
       COUNT(sales) AS weeks_with_sales,
       SUM(sales) AS total_sales,
       ROUND(AVG(sales), 2) AS avg_weekly_sales,
       SUM(COALESCE(instagram_spend, 0) + COALESCE(google_ads_spend, 0)
         + COALESCE(tv_spend, 0) + COALESCE(youtube_spend, 0)
         + COALESCE(newspaper_spend, 0) + COALESCE(influencer_spend, 0)
         + COALESCE(ott_spend, 0)) AS total_channel_spend
FROM weekly_marketing
GROUP BY year
ORDER BY year;

-- Q8: Holiday vs non-holiday weeks
SELECT holiday, COUNT(*) AS weeks, ROUND(AVG(sales), 2) AS avg_weekly_sales
FROM weekly_marketing
GROUP BY holiday
ORDER BY holiday;

-- Q9: Top 5 sales weeks
SELECT date, sales_promotion, sales
FROM weekly_marketing
WHERE sales IS NOT NULL
ORDER BY sales DESC
LIMIT 5;

-- Q10: Overall totals (sales/spend here is NOT channel ROI: most sales are baseline)
SELECT COUNT(sales) AS weeks_with_sales,
       SUM(sales) AS total_sales,
       SUM(COALESCE(instagram_spend, 0) + COALESCE(google_ads_spend, 0)
         + COALESCE(tv_spend, 0) + COALESCE(youtube_spend, 0)
         + COALESCE(newspaper_spend, 0) + COALESCE(influencer_spend, 0)
         + COALESCE(ott_spend, 0)) AS total_channel_spend_all_weeks
FROM weekly_marketing
WHERE sales IS NOT NULL;
