-- ============================================================
--  Email Campaign Performance Analysis
--  Author  : Unnati Prakash
--  Context : SaaS lifecycle email analytics — HubSpot/CRM export
--  Tables  : campaigns, email_events, users, subscriptions
-- ============================================================


-- ── 1. CAMPAIGN PERFORMANCE SUMMARY ────────────────────────
-- Aggregates key metrics per campaign: sent, opens, clicks, unsubscribes, conversions.
-- Used to identify top-performing lifecycle emails and report to stakeholders.

SELECT
    c.campaign_name,
    c.campaign_type,                          -- welcome | re-engagement | upsell | streak
    COUNT(DISTINCT e.user_id)                 AS total_sent,
    COUNT(DISTINCT CASE WHEN e.event_type = 'open'        THEN e.user_id END) AS opens,
    COUNT(DISTINCT CASE WHEN e.event_type = 'click'       THEN e.user_id END) AS clicks,
    COUNT(DISTINCT CASE WHEN e.event_type = 'unsubscribe' THEN e.user_id END) AS unsubscribes,
    COUNT(DISTINCT CASE WHEN e.event_type = 'conversion'  THEN e.user_id END) AS conversions,

    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.user_id END)
              / NULLIF(COUNT(DISTINCT e.user_id), 0), 2
    ) AS open_rate_pct,

    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'click' THEN e.user_id END)
              / NULLIF(COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.user_id END), 0), 2
    ) AS ctor_pct,                            -- Click-to-open rate

    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'conversion' THEN e.user_id END)
              / NULLIF(COUNT(DISTINCT e.user_id), 0), 2
    ) AS conversion_rate_pct

FROM campaigns c
JOIN email_events e ON c.campaign_id = e.campaign_id
WHERE c.sent_at >= DATEADD(month, -3, GETDATE())   -- last 90 days
GROUP BY c.campaign_name, c.campaign_type
ORDER BY open_rate_pct DESC;


-- ── 2. CUSTOMER SEGMENTATION BY ENGAGEMENT ─────────────────
-- Segments users into High / Medium / Low / Inactive buckets
-- based on 90-day email engagement. Used to build targeted HubSpot lists.

WITH engagement_scores AS (
    SELECT
        u.user_id,
        u.email,
        u.signup_date,
        u.plan_type,
        COUNT(DISTINCT CASE WHEN e.event_type = 'open'    THEN e.campaign_id END) AS emails_opened,
        COUNT(DISTINCT CASE WHEN e.event_type = 'click'   THEN e.campaign_id END) AS emails_clicked,
        MAX(e.event_timestamp)                                                     AS last_engaged_at
    FROM users u
    LEFT JOIN email_events e
        ON u.user_id = e.user_id
       AND e.event_timestamp >= DATEADD(day, -90, GETDATE())
    GROUP BY u.user_id, u.email, u.signup_date, u.plan_type
)
SELECT
    user_id,
    email,
    plan_type,
    emails_opened,
    emails_clicked,
    last_engaged_at,
    CASE
        WHEN emails_clicked >= 5                          THEN 'High Engagement'
        WHEN emails_opened  >= 5 AND emails_clicked >= 1 THEN 'Medium Engagement'
        WHEN emails_opened  >= 1                          THEN 'Low Engagement'
        ELSE                                                   'Inactive'
    END AS engagement_segment,
    DATEDIFF(day, last_engaged_at, GETDATE()) AS days_since_last_engagement
FROM engagement_scores
ORDER BY emails_clicked DESC;


-- ── 3. WEEK-OVER-WEEK OPEN RATE TREND ─────────────────────
-- Tracks open rate trend over time to spot deliverability drops or seasonal spikes.
-- Presented in Looker Studio dashboard for C-suite bi-weekly review.

SELECT
    DATEPART(year, e.event_timestamp)          AS yr,
    DATEPART(week, e.event_timestamp)          AS wk,
    c.campaign_type,
    COUNT(DISTINCT CASE WHEN e.event_type = 'sent' THEN e.user_id END) AS sent,
    COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.user_id END) AS opened,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.user_id END)
              / NULLIF(COUNT(DISTINCT CASE WHEN e.event_type = 'sent' THEN e.user_id END), 0), 2
    ) AS weekly_open_rate_pct
FROM email_events e
JOIN campaigns c ON e.campaign_id = c.campaign_id
WHERE e.event_timestamp >= DATEADD(week, -12, GETDATE())
GROUP BY DATEPART(year, e.event_timestamp), DATEPART(week, e.event_timestamp), c.campaign_type
ORDER BY yr, wk, c.campaign_type;


-- ── 4. CHURN RISK IDENTIFICATION ───────────────────────────
-- Flags paid subscribers who are disengaged — likely to churn.
-- Output fed into re-engagement campaign trigger in HubSpot.

SELECT
    u.user_id,
    u.email,
    u.plan_type,
    u.subscription_start_date,
    s.renewal_date,
    DATEDIFF(day, MAX(e.event_timestamp), GETDATE()) AS days_inactive,
    COUNT(DISTINCT e.campaign_id)                     AS total_emails_received,
    COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.campaign_id END) AS emails_opened
FROM users u
JOIN subscriptions s  ON u.user_id = s.user_id
LEFT JOIN email_events e ON u.user_id = e.user_id
WHERE
    s.status        = 'active'
    AND s.plan_type != 'free'
    AND s.renewal_date BETWEEN GETDATE() AND DATEADD(day, 30, GETDATE())
GROUP BY u.user_id, u.email, u.plan_type, u.subscription_start_date, s.renewal_date
HAVING
    DATEDIFF(day, MAX(e.event_timestamp), GETDATE()) > 21   -- no engagement in 3 weeks
    OR COUNT(DISTINCT CASE WHEN e.event_type = 'open' THEN e.campaign_id END) = 0
ORDER BY days_inactive DESC;


-- ── 5. PAID CAMPAIGN ATTRIBUTION — FIRST TOUCH ─────────────
-- Attributes each converted user to their first paid media touchpoint.
-- Used to calculate true channel-level ROAS and budget allocation.

WITH first_touch AS (
    SELECT
        t.user_id,
        t.channel,                 -- google_search | meta | linkedin | programmatic
        t.campaign_name,
        t.utm_medium,
        t.touchpoint_timestamp,
        ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.touchpoint_timestamp ASC) AS rn
    FROM ad_touchpoints t
),
conversions AS (
    SELECT user_id, conversion_value, converted_at
    FROM orders
    WHERE converted_at >= DATEADD(month, -3, GETDATE())
)
SELECT
    ft.channel,
    ft.campaign_name,
    COUNT(DISTINCT ft.user_id)           AS attributed_conversions,
    SUM(c.conversion_value)              AS total_revenue,
    SUM(ad.spend)                        AS total_spend,
    ROUND(SUM(c.conversion_value) / NULLIF(SUM(ad.spend), 0), 2) AS roas
FROM first_touch ft
JOIN conversions c     ON ft.user_id = c.user_id
JOIN ad_spend    ad    ON ft.campaign_name = ad.campaign_name
WHERE ft.rn = 1
GROUP BY ft.channel, ft.campaign_name
ORDER BY roas DESC;
