-- Apply once as the application schema owner, inside a transaction.
-- Fail on an existing schema. Never grant the importer access to public.spaces.
CREATE SCHEMA decision_bi;
REVOKE ALL ON SCHEMA decision_bi FROM PUBLIC;

CREATE VIEW decision_bi.sales WITH (security_barrier=true) AS
SELECT s.id || '-' || s.version AS scope_key,
       s.source AS data_source, s.version AS dataset_version,
       (i.line->>0)::date AS sale_date,
       md5(s.id || ':' || (i.line->>1)) AS order_key,
       i.line->>3 AS product,
       COALESCE(i.line->>6, 'Uncategorized') AS category,
       (i.line->>4)::integer AS units,
       (i.line->>5)::bigint AS revenue_cents
FROM public.spaces s
CROSS JOIN LATERAL json_array_elements(s.rows) AS i(line)
WHERE s.email IS NOT NULL;

CREATE VIEW decision_bi.forecasts WITH (security_barrier=true) AS
SELECT s.id || '-' || s.version AS scope_key, s.source AS data_source,
       s.version AS dataset_version, s.result->>'model' AS model,
       (point->>'day')::date AS forecast_date, 'Evaluation'::text AS kind,
       (point->>'actual')::bigint AS actual_cents,
       (point->>'predicted')::bigint AS predicted_cents,
       (point->>'error')::bigint AS error_cents
FROM public.spaces s
CROSS JOIN LATERAL json_array_elements(s.result->'history') AS h(point)
WHERE s.email IS NOT NULL AND s.job = 'ready'
UNION ALL
SELECT s.id || '-' || s.version, s.source, s.version, s.result->>'model',
       (s.result->>'end')::date + 1, 'Next day', NULL::bigint,
       (s.result->>'next')::bigint, NULL::bigint
FROM public.spaces s
WHERE s.email IS NOT NULL AND s.job = 'ready' AND s.result->>'next' IS NOT NULL;

CREATE VIEW decision_bi.scenarios WITH (security_barrier=true) AS
SELECT s.id || '-' || s.version AS scope_key, s.source AS data_source,
       s.version AS dataset_version, n AS newest_first,
       (item->>'change')::numeric AS price_change_pct,
       (item->>'elasticity')::numeric AS elasticity,
       (item->>'uplift')::numeric AS uplift_pct,
       (item->>'cost')::bigint AS unit_cost_cents,
       (item->>'marketing')::bigint AS marketing_cents,
       (item->>'units')::bigint AS projected_units,
       (item->>'revenue')::bigint AS projected_revenue_cents,
       (item->>'contribution')::bigint AS contribution_cents
FROM public.spaces s CROSS JOIN LATERAL json_array_elements(s.scenarios)
WITH ORDINALITY AS scenario(item,n)
WHERE s.email IS NOT NULL;
REVOKE ALL ON ALL TABLES IN SCHEMA decision_bi FROM PUBLIC;
