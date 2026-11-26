# customer-compass

Turn a plain orders export into RFM segments, lifetime value, churn signals, segment migration and ready-to-use campaign lists in one command.

[![CI](https://github.com/kevin-vasilescu/customer-compass/actions/workflows/ci.yml/badge.svg)](https://github.com/kevin-vasilescu/customer-compass/actions/workflows/ci.yml)
[![CodeQL](https://github.com/kevin-vasilescu/customer-compass/actions/workflows/codeql.yml/badge.svg)](https://github.com/kevin-vasilescu/customer-compass/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

## Why this exists

If you can export orders as CSV, you can learn who your best customers are, who is slipping away and who to contact next. It is built for owners, marketers and analysts at online shops, subscription boxes, cafes with loyalty programs and B2B distributors.

## Features

- RFM scores (mid-rank percentiles) and ten named segments with suggested actions.
- Purchase cadence, expected next order and lapse-risk flags.
- Revenue concentration, retention and a simple lifetime value estimate.
- Segment migration between two dates.
- Campaign CSV lists per segment.
- Markdown, JSON and CSV reports; deterministic sample data.

## Installation

```
pip install git+https://github.com/kevin-vasilescu/customer-compass.git
```

From source: `git clone https://github.com/kevin-vasilescu/customer-compass && cd customer-compass && pip install -e .`

## 60-second quickstart

Output below was captured from a real run (Python 3.12, pandas 2.2.3).

```
$ compass sample --customers 300 --out ./tmp
Wrote 3,651 orders for 300 customers to tmp/orders.csv

$ compass analyze ./tmp/orders.csv --out report.md
As of 2025-12-31
Customers: 300   Orders: 3,651
Revenue: 349,821.29   Gross profit: 110,377.90
Repeat rate: 62.7%   Retention: 74.2%   Predicted CLV: 704.34
Top 20.0% of customers earn 71.2% of revenue

Segment            Customers   Share       Revenue  Rev share
Champions                 73   24.3%    129,657.22      37.1%
Loyal                     22    7.3%    110,900.18      31.7%
Potential Loyalist        39   13.0%     24,608.19       7.0%
New Customers             18    6.0%      1,336.09       0.4%
Promising                 29    9.7%      4,345.32       1.2%
Can't Lose Them           24    8.0%     60,055.53      17.2%
At Risk                   17    5.7%     13,262.96       3.8%
About to Sleep            36   12.0%      3,142.72       0.9%
Lost                      42   14.0%      2,513.08       0.7%

Top 10 lapse-risk customers by gross profit:
  C00209  gross profit 1,919.70  540 days since last order (usually every 33)
  C00205  gross profit 1,519.60  552 days since last order (usually every 27)
  ...
warning: 338 rows have no cost; default margin 40% was applied.
Report written to report.md
```

Then run `compass lists ./tmp/orders.csv --out ./tmp/lists` for one CSV per segment plus `lapse_risk.csv` and `lists_index.csv`, and `compass migrate ./tmp/orders.csv` for segment transitions over the last 90 days.

## Python API

```python
from customer_compass import Config, analyze, load_orders

result = analyze(load_orders("orders.csv"), Config(default_margin=0.35))
print(result.kpis())
print(result.segments())
lists = result.lists()
```

## CLI reference

| Command | Purpose |
|---|---|
| `compass analyze` | Summary in the terminal, full report with `--out` |
| `compass lists` | Campaign CSVs per segment |
| `compass migrate` | Segment transitions over a look-back period |
| `compass validate` | Check a file, with row-numbered problems |
| `compass sample` | Generate synthetic orders |

Exit codes: 0 success, 1 data error, 2 usage error. Details are in [docs/usage.md](docs/usage.md).

## Input format

Required columns: `order_id`, `customer_id`, `order_date` (YYYY-MM-DD), `revenue`. Optional: `cost`, `customer_name`, `customer_email`, `channel`. Refunds must be netted upstream.

## How the metrics work

Formulas with worked examples are in [docs/formulas.md](docs/formulas.md). Judgment calls are in [docs/decisions.md](docs/decisions.md).

## Performance

Measured with `python benchmarks/bench.py 500000` on a 2-CPU Linux sandbox (Python 3.12.14, pandas 2.2.3): `analyze()` handled 500,000 orders and 99,337 customers in 1.76 s, and building the Markdown report including migration took a further 2.25 s.

## Privacy

Reports and the terminal summary never contain `customer_email`; names appear only in the top lapse-risk table. Campaign lists include contact columns when present, because that is their purpose. See [SECURITY.md](SECURITY.md).

## Development

```
python -m venv .venv
pip install -e ".[dev]"
ruff check .
pytest
```

## Limitations

- RFM uses all-time history.
- Percentile scoring is relative to your own customer base.
- CLV is a simple aggregate estimate, not a probabilistic model.
- One currency only; refunds must be netted upstream.
- Segment rules are a convention you may want to tune.
- HTML and Excel reports are not available yet.

## Roadmap

- HTML report with charts.
- Excel export.
- Property-based and golden-file tests.
- Static type checking in CI.

## License

MIT, see [LICENSE](LICENSE).
