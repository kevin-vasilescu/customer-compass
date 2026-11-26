# Formulas

Only orders dated on or before `as_of` with `revenue > 0` are used. `as_of` defaults to the latest order date.

## Gross profit
`revenue - cost` when cost is present, else `revenue * default_margin`.
Example: revenue 100, cost 60 gives 40. Revenue 50 without cost gives 50 x 0.40 = 20.

## Per customer
- `recency_days = as_of - last_order_date`; frequency = number of orders; monetary = total revenue; `aov = revenue / orders`.
- `avg_gap_days` = mean gap between consecutive orders (same-day orders give 0); none for one order.
- `expected_next_order = last_order_date + round(avg_gap_days)`.
- `overdue_ratio = recency_days / avg_gap_days` (none when the gap is missing or 0).
- `lapse_risk` when `orders >= lapse_min_orders` and `overdue_ratio >= lapse_overdue_ratio`.

Example: orders on 2025-01-01, 2025-01-11, 2025-02-10 with as_of 2025-04-01. Gaps 10 and 30, average 20. Recency 50. Ratio 2.5, three orders, so lapse risk. Expected next order 2025-02-10 + 20 days = 2025-03-02.

## RFM scores
For each metric, `p = (W + 0.5 E) / N`, where W is the number of customers strictly worse (larger recency, smaller frequency or revenue) and E the number with an equal value, itself included. Score = `min(bins, floor(p * bins) + 1)`.
Example (frequency, N = 10, values 1 x6, 2, 2, 3, 5): value 1 gives p = 0.30, score 2. Value 2 gives p = 0.70, score 4. Value 3 gives p = 0.85, score 5. Value 5 gives p = 0.95, score 5. If all values are equal, p = 0.5 and every score is 3.

## Segments
With `fm = (F + M) / 2`, the first matching rule wins:
1. Champions: R >= 4 and fm >= 4
2. Loyal: R >= 3 and fm >= 4
3. Can't Lose Them: R <= 2 and fm >= 4
4. New Customers: R >= 4 and exactly one order
5. Potential Loyalist: R >= 3 and fm >= 3
6. Promising: R >= 3
7. At Risk: R <= 2 and fm >= 3
8. About to Sleep: R = 2
9. Hibernating: R = 1 and fm >= 2
10. Lost: R = 1

## Pareto concentration
`k = ceil(top_share * customers)`. Customers are sorted by revenue descending (ties by customer_id). `top_share` is the revenue of the first k divided by total revenue.
Example: revenue 500, 300, 100, 40, 20, 15, 10, 8, 4, 3 (total 1000), k = 2, share = 800 / 1000 = 0.80.

## Retention and CLV
With `w = retention_window_days`, window A is `(as_of - 2w, as_of - w]` and window B is `(as_of - w, as_of]`.
- `retention = |active_A and active_B| / |active_A|`; `annual_churn = 1 - retention`.
- `expected_lifetime_years = min(1 / annual_churn, max_lifetime_years)`; with zero churn, `max_lifetime_years`.
- `annual_gp_per_active = gross profit in B / |active_B|`; `predicted_clv = annual_gp_per_active * expected_lifetime_years`.

Example: 200 active in A, 80 retained: retention 0.40, churn 0.60, lifetime 1.6667. Gross profit in B 60000 over 120 customers gives 500; CLV = 500 x 1.6667 = 833.33. With retention 0.95, 1 / 0.05 = 20 years, capped at 10.

## Migration
Segments are computed as of `as_of` and as of `as_of - lookback_days` (earlier orders only, earlier customers only). Customers missing from the earlier run have previous segment `(new)`.
