# Analytics Portfolio — Unnati Prakash

> Data Analyst | SQL · Python · A/B Testing · Customer Segmentation · Campaign Analytics

This repository contains SQL queries and Python scripts built from real-world SaaS marketing analytics work — covering email campaign performance, paid media ROI, A/B test validation, and customer segmentation.

---

## Projects

### SQL — `sql/email_campaign_analysis.sql`

Five production-style queries written for HubSpot/CRM data exports:

| Query | What it does |
|---|---|
| Campaign Performance Summary | Open rate, CTOR, conversion rate per campaign |
| Customer Engagement Segmentation | Segments users into High / Medium / Low / Inactive |
| Week-over-Week Open Rate Trend | Tracks deliverability & engagement trends over 12 weeks |
| Churn Risk Identification | Flags paid subscribers at renewal risk with no engagement |
| First-Touch Attribution + ROAS | Attributes conversions to paid channels via SQL joins |

**Skills demonstrated:** Aggregations, CTEs, Window Functions, CASE logic, Date arithmetic, JOINs

---

### Python — `python/ab_test_analyzer.py`

Statistical A/B test engine for email campaigns.

- **Input:** Campaign event data (opened / clicked / converted per variant)
- **Method:** Two-proportion z-test (scipy.stats)
- **Output:** p-value, confidence level, relative uplift %, winner declaration, per-segment breakdown, comparison charts

```
── A/B TEST RESULTS  —  Metric: OPENED ────────────
  Variant A  :  38.2%   (n=1000)
  Variant B  :  43.6%   (n=1000)
  Uplift     :  +14.14%
  P-value    :  0.0008
  Confidence :  99.92%
  Significant:  YES ✓
  Winner     :  Variant B
```

**Skills demonstrated:** Hypothesis testing, Statistical significance, pandas, scipy, matplotlib, seaborn

---

### Python — `python/campaign_roi_analyzer.py`

Paid campaign ROAS & ROI analyzer for Google Ads + Meta Ads data.

- Calculates ROAS, CPA, CTR, CPM per channel over 90 days
- Week-over-week ROAS trend lines per channel
- Spend vs Revenue bubble chart (sized by conversions)
- Exports Looker Studio / Power BI-ready CSV

**Skills demonstrated:** pandas, matplotlib, seaborn, data aggregation, business KPI calculation, dashboard-ready exports

---

### Python — `python/customer_segmentation.py`

RFM (Recency · Frequency · Monetary) customer segmentation model.

- Scores 1,000+ users on R, F, M dimensions using quartile-based binning
- Maps users to 8 named behavioral cohorts (Champion, Loyal, At Risk, Cannot Lose, Lost, etc.)
- Recommends targeted email campaign per segment
- Exports HubSpot-import-ready CSV for lifecycle automation

```
Segment                    Users   Avg Revenue   Recommended Campaign
Champion                     87     ₹8,240       Referral program + loyalty reward
Loyal                       134     ₹5,100       Upsell to Pro + feature adoption
At Risk                     210     ₹3,800       Re-engagement: "We miss you" + incentive
Lost                        198       ₹620       Final win-back or sunset
```

**Skills demonstrated:** RFM modeling, pandas, customer lifecycle analytics, segmentation logic, HubSpot integration

---

## Tech Stack

| Category | Tools |
|---|---|
| Languages | SQL · Python |
| Python Libraries | pandas · numpy · scipy · matplotlib · seaborn |
| Analytics Platforms | Google Analytics 4 · Looker Studio · Power BI · HubSpot |
| Ad Platforms | Google Ads · Meta Ads Manager |
| Automation | n8n · Gemini AI · Google Tag Manager |

---

## About

**Unnati Prakash** — Digital Marketing Analyst & B.Tech ECE graduate with hands-on experience in data-driven campaign analytics, AI-powered automation, and customer segmentation for SaaS products.

- Email: unnatiprakash123@gmail.com
- LinkedIn: [linkedin.com/in/unnati-prakash-7656b827b](https://linkedin.com/in/unnati-prakash-7656b827b)
- Location: Gurgaon, India
