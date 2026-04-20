# Factor_Workbench
# Factor Workbench Demo

`Factor_Workbench_Demo` is a minimal foundation repo for future factor research.
It carries over the useful backtest engine ideas from `Factor-Lake`, but removes
the UI, Supabase, and deployment layers so the MVP runs through simple Python
file I/O.

## What Is Included

- Annual rebalancing backtest engine
- Static Russell benchmark and risk-free series
- Factor registry ready for adding new research factors
- CSV-based market data loader and output writer
- Small sample dataset for an end-to-end demo
- Focused pytest coverage for the new foundation

## What Is Not Included

- Streamlit UI
- Supabase integration
- Security/CI helper scripts
- Legacy docs and diagrams

## Quick Start

```bash
cd Factor_Workbench_Demo
python3 -m pip install -r requirements.txt
python3 run_demo.py
```

Outputs are written to `data/output/`:

- `backtest_summary.json`
- `yearly_returns.csv`
- `yearly_comparisons.csv`
- `holdings.csv`

## Demo Input Contract

The CSV loader supports the old `Factor-Lake` naming conventions and standardizes
them into the workbench schema. At minimum, your input file should include:

- `Ticker` or `Ticker-Region`
- `Date` or `Year`
- `Ending Price`
- `Next_Year_Return`
- One or more factor columns from `factor_workbench/factors.py`

## Running With A Custom File

```bash
python3 run_demo.py \
  --input /path/to/your_factor_data.csv \
  --start-year 2020 \
  --end-year 2023 \
  --initial-aum 100000
```

## Tests

```bash
cd Factor_Workbench_Demo
python3 -m pytest -q
```
