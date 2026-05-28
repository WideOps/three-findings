-- Sample dataset for the three-findings scaffold.
--
-- Creates a small, deliberately-messy e-commerce dataset so you can run the
-- agent against something real-ish without wiring up your own data. There is
-- one planted "finding" in here: a checkout abandonment spike in EMEA on one
-- day, correlated with a spike in support tickets mentioning a payment
-- provider. A good run will surface it. (Don't tell the agent that.)
--
-- Usage:
--   bq query --use_legacy_sql=false --project_id=YOUR_PROJECT \
--     --dataset_id=YOUR_DATASET < examples/sample_data.sql
--
-- Replace `demo` below with your dataset name if different.

-- Orders: a partitioned table (partition on order_date keeps agent queries cheap).
CREATE OR REPLACE TABLE demo.orders
PARTITION BY order_date AS
SELECT
  GENERATE_UUID() AS order_id,
  order_date,
  region,
  CAST(ROUND(20 + RAND() * 180, 2) AS NUMERIC) AS amount,
  IF(RAND() < abandon_rate, 'abandoned', 'completed') AS status,
  IF(RAND() < 0.5, 'ProviderPay', 'FastCharge') AS payment_provider
FROM (
  SELECT
    d AS order_date,
    r AS region,
    -- Baseline abandonment ~6%, but EMEA on 2026-05-19 spikes to ~30%.
    CASE
      WHEN r = 'EMEA' AND d = DATE '2026-05-19' THEN 0.30
      ELSE 0.06
    END AS abandon_rate
  FROM UNNEST(GENERATE_DATE_ARRAY(DATE '2026-05-01', DATE '2026-05-27')) AS d
  CROSS JOIN UNNEST(['EMEA', 'NA', 'APAC']) AS r
  -- ~200 orders per region per day
  CROSS JOIN UNNEST(GENERATE_ARRAY(1, 200)) AS n
);

-- Support tickets: free-text, with a planted spike on the same day in EMEA.
CREATE OR REPLACE TABLE demo.support_tickets AS
SELECT
  GENERATE_UUID() AS ticket_id,
  created_date,
  region,
  body
FROM (
  SELECT
    d AS created_date,
    r AS region,
    CASE
      WHEN r = 'EMEA' AND d = DATE '2026-05-19' AND RAND() < 0.7
        THEN 'Payment failed at checkout using ProviderPay, please help'
      ELSE 'General question about my order'
    END AS body
  FROM UNNEST(GENERATE_DATE_ARRAY(DATE '2026-05-01', DATE '2026-05-27')) AS d
  CROSS JOIN UNNEST(['EMEA', 'NA', 'APAC']) AS r
  -- baseline ~15 tickets/region/day, EMEA spike day gets ~80
  CROSS JOIN UNNEST(
    GENERATE_ARRAY(1, IF(r = 'EMEA' AND d = DATE '2026-05-19', 80, 15))
  ) AS n
);

-- Sessions: web sessions, mildly messy (some null durations).
CREATE OR REPLACE TABLE demo.sessions AS
SELECT
  GENERATE_UUID() AS session_id,
  session_date,
  region,
  device,
  IF(RAND() < 0.05, NULL, CAST(ROUND(30 + RAND() * 600) AS INT64)) AS duration_seconds
FROM
  UNNEST(GENERATE_DATE_ARRAY(DATE '2026-05-01', DATE '2026-05-27')) AS session_date
  CROSS JOIN UNNEST(['EMEA', 'NA', 'APAC']) AS region
  CROSS JOIN UNNEST(['mobile', 'desktop']) AS device
  CROSS JOIN UNNEST(GENERATE_ARRAY(1, 150)) AS n;
