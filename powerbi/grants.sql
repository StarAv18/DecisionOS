-- Provision decision_bi_reader separately as a dedicated login without inherited
-- owner or broad read privileges. Use a secure password manager.
GRANT USAGE ON SCHEMA decision_bi TO decision_bi_reader;
GRANT SELECT ON decision_bi.sales, decision_bi.forecasts, decision_bi.scenarios TO decision_bi_reader;
