# Interview Q&A — Marketing Campaign ROI & Spend Optimization

12 questions, each with a short, simple, speak-ready answer. Say the answer
in your own words; the numbers are real and come from `outputs/kpi_summary.json`.

---

**Q1. Tell me about this project in 30 seconds.**
I analysed 209 weeks of marketing spend across 7 channels — Instagram,
Google Ads, TV, YouTube, Newspaper, Influencer and OTT — against weekly
sales. I used OLS regression with competitor spend, holiday and promotion
controls. Instagram gave the best reliable return, about 7 units of sales
per 1 unit of spend, and I recommended shifting budget from TV and YouTube
toward Instagram, Google Ads and OTT.

**Q2. Where did the data come from?**
A public Kaggle dataset called "Marketing Mix Modelling dataset". It is CC0
public domain, so it is safe to publish. 209 weekly rows, January 2022 to
December 2025. The currency is not labelled, so I report everything in
dataset units, not rupees.

**Q3. What was the biggest data problem?**
Missing values — 437 missing cells. Every week was missing at least one
channel, so complete rows were zero. I could not just drop rows. I filled
missing channel spend with zero, meaning the channel was not run that week,
and I stated that assumption clearly in the README.

**Q4. How do you know zero-fill is correct?**
I tested the alternative. If I median-fill the blanks instead, R-squared
collapses from 0.56 to 0.08. So the data behaves like blank means "not run".
It does not prove it, but it strongly supports it. That sensitivity check is
saved in the outputs.

**Q5. Why OLS regression?**
Because I need marginal return per channel while controlling for other
channels, competitor spend and promotions at the same time. A simple
correlation would mix everything together. OLS is simple, explainable, and
the coefficient directly means extra sales per extra unit of spend.

**Q6. What does the Instagram coefficient of 7.04 mean?**
Holding all other channels, competitor spend, holiday and promotion
constant, 1 extra unit of Instagram spend is associated with about 7.04
extra units of sales that week. I say "associated" because this is
observational data, not a randomised experiment.

**Q7. Newspaper shows 24.68x. Why didn't you recommend newspaper?**
Because newspaper is only about 2% of total spend. The estimate sits on a
tiny base with a very wide confidence interval. If we suddenly spend 10
times more, saturation will kill that return. So I flagged it as unreliable
and excluded it from the recommendation. That was a deliberate honesty call.

**Q8. What is R-squared here, and is 0.56 good?**
R-squared 0.56 means the model explains about 56% of weekly sales
variation. For weekly marketing data with only spend, promotion, holiday
and competitor variables, that is reasonable. The rest is price, stock,
seasonality and other things not in the dataset.

**Q9. Overall sales divided by spend is 9.28x. Is that the ROI?**
No, and I never quote it as ROI. Most sales are baseline — the intercept is
about 1.47 million per week before any channel effect. Dividing total sales
by total spend credits marketing for sales that would happen anyway. The
channel coefficients are the honest marginal numbers.

**Q10. Which promotion worked best?**
BOGO had the strongest point estimate after controlling for spend. Coupons
were about 41,560 per week lower, Normal 93,173 lower, Flash Sale 127,157
lower. But the confidence intervals cross zero, so it is suggestive, not
conclusive. And it is an observational comparison, not an A/B test — there
was no randomisation in this data.

**Q11. What did you actually recommend, and what is it worth?**
Shift 10% of TV and YouTube spend — the two weakest reliable channels —
split equally into Instagram, Google Ads and OTT. Under the model that is
about 3.85 million extra sales units over the period, roughly 18,676 per
week, at the same total budget. I present it as a test to run in phases,
not a guarantee, because the model assumes returns stay constant.

**Q12. What are the limitations? What would you do next?**
Four things. One, the zero-fill assumption is load-bearing. Two, it is
observational, so causality is not proven. Three, the model is linear — no
saturation or adstock carry-over. Four, there are no conversions or
customers, so no CAC. Next I would add adstock and saturation curves, fix
the data logging so blanks become explicit zeros, and run a small
randomised geo or promotion test to validate the shift before scaling it.
