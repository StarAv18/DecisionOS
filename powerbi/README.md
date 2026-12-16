# DecisionOS for Power BI Desktop

## Open the synthetic report

1. Download the [repository ZIP](https://github.com/StarAv18/DecisionOS/archive/refs/heads/main.zip) and extract it to a short local path on Windows. Keep DecisionOS.pbip, DecisionOS.Report and DecisionOS.SemanticModel together in the powerbi folder.
2. Open **DecisionOS.pbip** in a current Power BI Desktop. If needed, enable the Power BI Project and enhanced report format (PBIR) options under File → Options and settings → Options → Preview features and restart Desktop.
3. Select **Home → Refresh**. Git excludes the local model cache. All three Power Query sources read compressed synthetic rows included in model.bim. This copy needs no database credentials. Use File → Save As to create a local PBIX if desired.
4. Explore Sales overview, Product analytics, Business performance and Forecast quality. Date, category and product slicers are page-specific. Drill down from category to product on Business performance. Pricing alternatives and forecast metrics cover the complete dataset.

This project is a draft until opened and refreshed in Windows Desktop. Local checks used Microsoft report schemas and Tabular Object Model deserialization. The test suite decodes the sample rows and checks visual bindings, layout and forecast parity. These checks cannot verify live DAX evaluation, rendering or Service permissions.

### Reference values

The synthetic orders run from May 6 to December 1, 2026. The 6,485 input lines produced 6,078 completed items. Clear slicers for $356,452.24 revenue, 5,234 distinct orders and 7,604 units. Select November 2 through December 1 for $59,446.67. Growth stays blank until there is a complete preceding period. The seasonal median model has 27.15% WAPE over 14 evaluation days and a December 2 prediction of $1,823.76. Scenario assumptions include $12 per unit, $500 marketing and elasticity of −1.3. These are illustrative alternatives.

For local role testing, use View as → WorkspaceReader with Other user set to `demo-1`. A different identity should have no fact rows. The public project contains only synthetic data. Keep private versions outside this repository.

## Optional private report

The website's Analytics page works independently. Microsoft embedding requires a private report and a configured Power BI Service workspace. In a separate copy, replace the three synthetic queries with the corresponding .pq sources below, extend Dates using measures.dax, update the synthetic page headings, footers and date limits, and repeat the isolation checks. The four pages, measures, relationships, theme and role already exist in the project. The instructions below also support rebuilding from scratch. Never upload a private model cache to GitHub.

## Prepare PostgreSQL

1. Use the same database as FastAPI. For a new installation start the API first to create public.spaces. Run `psql -X -v ON_ERROR_STOP=1 -1 -f powerbi/views.sql` as its owner with connection settings supplied securely. The DecisionOS Neon branch already has these views. Check with `SELECT table_name FROM information_schema.views WHERE table_schema='decision_bi'` before installing. The script deliberately fails on an existing schema.
2. Have an administrator provision a dedicated LOGIN named decision_bi_reader with no elevated memberships, no ownership and no access to public.spaces. Use TLS and a managed password. Apply grants.sql as owner. Verify as the reader that all three views allow SELECT and `SELECT has_table_privilege(current_user,'public.spaces','SELECT')` returns false. This service login reads all registered workspaces. Never distribute it or give viewers database access.
3. Use separate registered accounts with synthetic data for verification. Temporary sessions are excluded. Use the built-in synthetic demo in a registered account and run Forecasts for history. Save a scenario. A second test account can use [example.csv](example.csv), a synthetic four-day fixture too short for forecasting. Importing replaces the current snapshot.

The views expand only the required JSON fields from registered snapshots. Sales contains completed lines after discounts. Order identifiers are scoped hashes. No customer, email, password or session fields are projected. Forecasts contains the selected model's holdout and one next-day prediction. Rerun models saved before history was available. Scenarios preserves the saved alternatives. Import mode avoids expanding JSON on every visual interaction. Refresh still scans all eligible snapshots. Monitor refresh time before increasing volume.

## Author the model

1. In Desktop choose Transform data → Manage parameters. Create required Text parameters PgServer (direct Neon hostname from Connect, without a scheme or password) and PgDatabase (neondb for this deployment). Use encrypted PostgreSQL connections, Database authentication as the reader and Organizational privacy. Use Import. Disable automatic date/time and relationship detection.
2. Create three blank queries named Sales, Forecasts and Scenarios. Paste the corresponding .pq file into each Advanced Editor. Set sale_date and forecast_date to Date, cents, units, newest_first and dataset_version to Whole number, scenario rates to Decimal number and remaining keys and labels to Text. Apply changes. Ensure identifiers and category labels differ by more than case because Power BI can fold case.
3. Add the Dates table from [measures.dax](measures.dax) with New table. Extend its public date range if needed. Mark Dates as a date table on Date. Create only two active one-to-many single-direction relationships from Dates[Date] to Sales[sale_date] and Forecasts[forecast_date]. Leave Scenarios separate. Use New measure for each remaining definition. Format USD measures with two decimals, growth and WAPE as percentages with two decimals and counts as integers.
4. **Mandatory isolation**. In Manage roles create WorkspaceReader. Set a separate DAX rule on each of Sales, Forecasts and Scenarios using `EXACT([scope_key], USERNAME())`. Hide scope_key and order_key in report view. Never copy private values into unfiltered dimensions or calculated summary tables. View as WorkspaceReader plus Other user with one synthetic scope_key at a time. Check every page, slicer and drill-down. An invalid key or earlier dataset version must show no business data. Do this again through the embedded app before using sensitive data. Never grant end users workspace editing or model Build rights.

## Lay out the report

Import theme.json under View → Themes. Use a 16:9 canvas, a source and dataset_version header from the relevant fact, white cards and a two-column chart grid. Keep the Synthetic demo label visible. Mark fixture CSV runs as synthetic in the report title. In Mobile layout stack slicers, cards and charts in that order.

- **Overview**. Add cards for Revenue, Orders, Average order value, Units sold and Revenue growth. Use a Between slicer on Dates[Date] within the observed period and a Sales[category] dropdown. Sync both across the first three pages only. Plot Daily revenue against Month start → Date with drill enabled. Add a second trend on Week start (Monday). Select the last 30 observed days to match the app default. Growth compares an equal contiguous prior window and stays blank for incomplete history or zero prior revenue.
- **Products**. Use horizontal bars by product, Top N 10 by Units sold, descending. Add a matrix by category → product with Units sold, Orders and Revenue. Enable drill and cross-filtering. Distinct orders are recalculated at each level. Category counts need not sum to the total.
- **Performance**. Use columns for Revenue and a secondary line for Orders by Date. Add sorted category revenue bars and a product slicer. Show scenario alternatives separately in a table with newest_first, price_change_pct, projected_units, Projected revenue and Contribution. Disable totals. Label these workspace-wide projections and keep sales filters off the table.
- **Forecast quality**. Keep this page independent of sales filters. Show model, Next day sales, MAE, RMSE and WAPE. Plot Actual and Predicted on forecast_date with a visual filter for Evaluation. Plot MAE on the same daily axis for absolute error. Keep the next-day card outside that filter. Errors are lower-is-better, measured over 14 rolling past-only predictions. WAPE is blank with zero actual total.

## Publish and configure

Publish to a private Power BI workspace with a supported [embedding capacity](https://learn.microsoft.com/power-bi/developer/embedded/embedded-capacity). Confirm tenant licensing and costs first. Never use Publish to web. Set the semantic model's PostgreSQL credentials and scheduled refresh in the service. Use a supported cloud connection or a configured gateway with the same server and database. Refresh after imports, forecasts and scenario changes. A replacement changes scope_key immediately for new tokens, so an old import may appear empty. Existing tokens can remain valid for up to 15 minutes. Remove obsolete imported data through refresh.

Register a single-tenant Entra app. Restrict the Fabric tenant settings for embedding and service principal API access to its security group. Give the principal Member access to this dedicated workspace per [Microsoft's guidance](https://learn.microsoft.com/power-bi/developer/embedded/embed-service-principal). Use a single semantic model and one standard report in that workspace. Set these secrets and identifiers **only on FastAPI** in Render Environment or a local secret manager and restart the server.

| Variable | Value |
|---|---|
| POWERBI_TENANT_ID | Entra directory ID |
| POWERBI_CLIENT_ID | Application ID |
| POWERBI_CLIENT_SECRET | Secret value, rotated before expiry |
| POWERBI_WORKSPACE_ID | Workspace GUID |
| POWERBI_REPORT_ID | Published report GUID |
| POWERBI_DATASET_ID | Semantic model GUID |

POST /api/v1/powerbi/embed uses the signed-in session and server-selected report. FastAPI obtains an Entra token, verifies the report's dataset, then requests a read-only Microsoft embed token for WorkspaceReader with the workspace ID and snapshot version joined by a hyphen. Only the short-lived embed token and report configuration reach the SDK. Keep tokens out of logs. No Microsoft settings belong in Next.js.

## Acceptance and recovery

Compare the fixture against the unfiltered report and Analytics → All dates. Expect $69.00 net, 4 orders, 9 units, $17.25 average, $35 Kitchen and $34 Apparel. November 3–4, 2026 gives −35.71% against November 1–2. The built-in demo has 16.57% WAPE on the reference run. Compare with the active Forecasts page after refresh. Verify two separate accounts, invalid role identity, token renewal, expired session, phone layout and service refresh before enabling private data.

If a report is blank, verify the current version and refresh, then test the role. For a 502 check the tenant setting, secret expiration, workspace grants, capacity and report-to-model mapping. Disable embedding by unsetting the server configuration and restarting. Revoke reader access and stop refresh if retiring the model. The additive views can remain unused. Legacy builds expect six-field lines, so verify compatibility with categorized imports before reverting application code.
