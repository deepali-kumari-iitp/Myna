-- ============================================================================
-- Myna Mahila Foundation — Myna Bolo Digital Platform
-- Task C: SQL Assessment (Dialect: SQLite 3.x)
-- Database: myntra/data/myna_bolo.db (built from cleaned tables)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1. Total number of unique registered users, overall and by state.
-- Demonstrates: CTE, GROUP BY, Window Function SUM() OVER ()
-- ----------------------------------------------------------------------------
WITH state_totals AS (
    SELECT
        state,
        COUNT(DISTINCT user_id) AS unique_users
    FROM users
    GROUP BY state
)
SELECT
    state,
    unique_users,
    SUM(unique_users) OVER () AS overall_unique_users,
    ROUND(100.0 * unique_users / SUM(unique_users) OVER (), 2) AS pct_of_users
FROM state_totals
ORDER BY unique_users DESC, state ASC;


-- ----------------------------------------------------------------------------
-- Q2. Total events by event_name and platform.
-- Demonstrates: GROUP BY aggregation on cleaned, valid-taxonomy events
-- Note: Excludes orphan U9999 (quarantined) and flags/excludes E00021
-- ('unknown_event', quality_flag = 'INVALID_EVENT_NAME') from product event mix.
-- ----------------------------------------------------------------------------
SELECT
    event_name,
    platform,
    COUNT(*) AS total_events,
    COUNT(DISTINCT user_id) AS unique_users
FROM events
WHERE quality_flag NOT LIKE '%INVALID_EVENT_NAME%'
GROUP BY event_name, platform
ORDER BY total_events DESC, event_name ASC, platform ASC;


-- ----------------------------------------------------------------------------
-- Q3. Number of users who started a chatbot interaction, and % of registered users.
-- Demonstrates: CTEs, LEFT JOIN, Conditional Aggregation, Telemetry Reconciliation
-- Note: Compares 'chatbot_start' event telemetry vs 'chatbot_interactions' logs,
-- surfacing a key tracking gap between event instrumentation and chatbot logs.
-- ----------------------------------------------------------------------------
WITH total_reg AS (
    SELECT COUNT(DISTINCT user_id) AS reg_users FROM users
),
event_starters AS (
    SELECT COUNT(DISTINCT user_id) AS users_via_chatbot_start_event
    FROM events
    WHERE event_name = 'chatbot_start'
),
log_starters AS (
    SELECT COUNT(DISTINCT user_id) AS users_via_interaction_logs
    FROM chatbot_interactions
)
SELECT
    r.reg_users AS total_registered_users,
    e.users_via_chatbot_start_event,
    ROUND(100.0 * e.users_via_chatbot_start_event / r.reg_users, 2) AS pct_via_chatbot_start_event,
    l.users_via_interaction_logs,
    ROUND(100.0 * l.users_via_interaction_logs / r.reg_users, 2) AS pct_via_interaction_logs
FROM total_reg r
CROSS JOIN event_starters e
CROSS JOIN log_starters l;


-- ----------------------------------------------------------------------------
-- Q4. Monthly active users (unique users with at least one event in each month).
-- Demonstrates: Date truncation (strftime), NULL & quality filtering, GROUP BY
-- Note: Excludes E00031 (NULL timestamp) and E00021 ('unknown_event').
-- Includes an explicit flag for post-cutoff (> 2026-12-02) future-dated months.
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', event_timestamp) AS calendar_month,
    COUNT(DISTINCT user_id) AS monthly_active_users,
    COUNT(*) AS total_events,
    CASE
        WHEN strftime('%Y-%m', event_timestamp) > '2026-12' THEN 'FUTURE_DATED'
        WHEN strftime('%Y-%m', event_timestamp) = '2026-12' THEN 'PARTIAL_FUTURE_AFTER_DEC_02'
        ELSE 'AS_OF_DEC_02'
    END AS timeline_status
FROM events
WHERE event_timestamp IS NOT NULL
  AND quality_flag NOT LIKE '%INVALID_EVENT_NAME%'
GROUP BY strftime('%Y-%m', event_timestamp)
ORDER BY calendar_month ASC;


-- ----------------------------------------------------------------------------
-- Q5. User-level summary: signup date, total events, total chatbot interactions,
-- and most recent activity date.
-- Demonstrates: Pre-aggregated CTEs + LEFT JOINs (prevents 1:N join fan-out).
-- ----------------------------------------------------------------------------
WITH user_events AS (
    SELECT
        user_id,
        COUNT(*) AS total_events,
        MAX(event_timestamp) AS last_event_ts
    FROM events
    GROUP BY user_id
),
user_chats AS (
    SELECT
        user_id,
        COUNT(*) AS total_chatbot_interactions,
        MAX(interaction_timestamp) AS last_chat_ts
    FROM chatbot_interactions
    GROUP BY user_id
)
SELECT
    u.user_id,
    u.signup_date,
    u.state,
    u.acquisition_channel,
    u.platform,
    COALESCE(ue.total_events, 0) AS total_events,
    COALESCE(uc.total_chatbot_interactions, 0) AS total_chatbot_interactions,
    CASE
        WHEN ue.last_event_ts IS NULL AND uc.last_chat_ts IS NULL THEN NULL
        WHEN ue.last_event_ts IS NULL THEN uc.last_chat_ts
        WHEN uc.last_chat_ts IS NULL THEN ue.last_event_ts
        WHEN ue.last_event_ts >= uc.last_chat_ts THEN ue.last_event_ts
        ELSE uc.last_chat_ts
    END AS most_recent_activity_date
FROM users u
LEFT JOIN user_events ue ON u.user_id = ue.user_id
LEFT JOIN user_chats uc ON u.user_id = uc.user_id
ORDER BY u.user_id ASC;


-- ----------------------------------------------------------------------------
-- Q6. Rank states by number of registered users using a window function.
-- Demonstrates: CTE + DENSE_RANK() OVER (ORDER BY ...)
-- Note: 'Unknown' (U0008) is kept explicit so no user is silently dropped.
-- ----------------------------------------------------------------------------
WITH state_counts AS (
    SELECT
        state,
        COUNT(*) AS registered_users
    FROM users
    GROUP BY state
)
SELECT
    DENSE_RANK() OVER (ORDER BY registered_users DESC) AS state_rank,
    state,
    registered_users,
    ROUND(100.0 * registered_users / SUM(registered_users) OVER (), 2) AS share_pct
FROM state_counts
ORDER BY state_rank ASC, state ASC;


-- ----------------------------------------------------------------------------
-- Q7. Users active in their signup month who did NOT record any event in the
-- following calendar month (Month+1 Churn / Non-Retention).
--
-- Retention Definition:
--   A user is "retained in Month+1" if they have >= 1 timestamped event in the
--   calendar month immediately following their signup_date's calendar month.
--   Users active in their signup month with 0 events in Month+1 are flagged
--   as dropped off.
--
-- Limitations:
--   1. E00031 has NULL event_timestamp and cannot be assigned to a calendar month.
--   2. Calendar-month bucketing treats a signup on Aug 31 + event on Sep 1 as
--      Month+1 retained, whereas Aug 1 + Aug 30 is only Month-0 active.
--   3. Only events table is used per prompt ("record any event"); chatbot
--      interactions without a matching event row are not counted here.
-- ----------------------------------------------------------------------------
WITH user_months AS (
    SELECT DISTINCT
        user_id,
        strftime('%Y-%m', event_timestamp) AS activity_month
    FROM events
    WHERE event_timestamp IS NOT NULL
      AND quality_flag NOT LIKE '%INVALID_EVENT_NAME%'
),
cohort_base AS (
    SELECT
        u.user_id,
        u.signup_date,
        u.acquisition_channel,
        u.platform,
        strftime('%Y-%m', u.signup_date) AS signup_month,
        strftime('%Y-%m', date(u.signup_date, 'start of month', '+1 month')) AS next_month
    FROM users u
)
SELECT
    c.user_id,
    c.signup_date,
    c.signup_month,
    c.next_month,
    c.acquisition_channel,
    c.platform
FROM cohort_base c
INNER JOIN user_months m0
    ON c.user_id = m0.user_id AND c.signup_month = m0.activity_month
LEFT JOIN user_months m1
    ON c.user_id = m1.user_id AND c.next_month = m1.activity_month
WHERE m1.user_id IS NULL
ORDER BY c.signup_month ASC, c.user_id ASC;

