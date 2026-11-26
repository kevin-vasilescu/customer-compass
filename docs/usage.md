# Usage

## Commands
- `compass analyze ORDERS_CSV [--as-of DATE] [--default-margin 0.4] [--format md|json|csv] [--out PATH] [--top N]`
- `compass lists ORDERS_CSV --out DIR [--segment NAME] [--as-of DATE]`
- `compass migrate ORDERS_CSV [--lookback-days 90] [--format md|json|csv] [--out PATH]`
- `compass validate ORDERS_CSV`
- `compass sample [--customers 2000] [--months 30] [--seed 42] --out DIR`

Exit codes: 0 success, 1 data or validation error, 2 usage error.

## Input columns
Required: `order_id` (unique), `customer_id`, `order_date` (YYYY-MM-DD, datetimes are truncated), `revenue` (net of tax and shipping, refunds netted upstream). Optional: `cost`, `customer_name`, `customer_email`, `channel`.

## JSON schema (version 1)
Top-level keys: `schema_version`, `as_of`, `rows`, `warnings`, `kpis`, `segments`, `rfm_grid`, `pareto` (`top_customers`, `top_share`, `curve`), `retention`, `top_lapse_risk`, `migration` (`previous_date`, `matrix`, `top_flows`). Missing values are `null`; emails are never included.

## CSV outputs
`analyze --format csv` writes the customer table. Campaign lists contain: customer_id, customer_name, customer_email (when present), rfm_code, recency_days, orders, revenue, gross_profit, last_order_date, suggested_action; `lapse_risk.csv` adds overdue_ratio and expected_next_order.
