import argparse
import json
from pathlib import Path

import pandas as pd

from factor_workbench import load_market_data_csv, resolve_factors, run_backtest


DEFAULT_FACTORS = [
    "6-Mo Momentum %",
    "ROE using 9/30 Data",
    "Book/Price",
]


def build_parser() -> argparse.ArgumentParser:
    repo_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Run the Factor Workbench MVP demo.")
    parser.add_argument(
        "--input",
        default=str(repo_root / "data" / "input" / "sample_factor_data.csv"),
        help="CSV file containing standardized factor input data.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(repo_root / "data" / "output"),
        help="Directory where result files should be written.",
    )
    parser.add_argument("--start-year", type=int, default=2020)
    parser.add_argument("--end-year", type=int, default=2023)
    parser.add_argument("--initial-aum", type=float, default=100000.0)
    parser.add_argument(
        "--top-pct",
        type=float,
        default=34.0,
        help="Portfolio selection percentile for each factor.",
    )
    parser.add_argument(
        "--factors",
        nargs="+",
        default=DEFAULT_FACTORS,
        help="Exact factor names from factor_workbench.factors.AVAILABLE_FACTORS.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data = load_market_data_csv(args.input)
    factors = resolve_factors(args.factors)
    results = run_backtest(
        data,
        factors,
        start_year=args.start_year,
        end_year=args.end_year,
        initial_aum=args.initial_aum,
        top_pct=args.top_pct,
    )

    summary = {
        "input_file": str(Path(args.input).resolve()),
        "selected_factors": args.factors,
        "start_year": args.start_year,
        "end_year": args.end_year,
        "initial_aum": args.initial_aum,
        "final_value": results["final_value"],
        "sharpe_portfolio": results["sharpe_portfolio"],
        "sharpe_benchmark": results["sharpe_benchmark"],
        "information_ratio": results["information_ratio"],
        "portfolio_beta": results["portfolio_beta"],
        "max_drawdown_portfolio": results["max_drawdown_portfolio"],
        "max_drawdown_benchmark": results["max_drawdown_benchmark"],
        "win_rate": results["win_rate"],
    }

    yearly_returns = pd.DataFrame(
        {
            "year": results["years"][1:],
            "portfolio_return_pct": [value * 100 for value in results["yearly_returns"]],
            "benchmark_return_pct": results["benchmark_returns"],
            "portfolio_value": results["portfolio_values"][1:],
        }
    )

    pd.DataFrame(results["yearly_comparisons"]).to_csv(
        output_dir / "yearly_comparisons.csv",
        index=False,
    )
    pd.DataFrame(results["holdings"]).to_csv(output_dir / "holdings.csv", index=False)
    yearly_returns.to_csv(output_dir / "yearly_returns.csv", index=False)

    with open(output_dir / "backtest_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    print(f"Wrote summary to {output_dir / 'backtest_summary.json'}")
    print(f"Wrote yearly returns to {output_dir / 'yearly_returns.csv'}")
    print(f"Wrote yearly comparisons to {output_dir / 'yearly_comparisons.csv'}")
    print(f"Wrote holdings to {output_dir / 'holdings.csv'}")


if __name__ == "__main__":
    main()
