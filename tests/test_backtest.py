from pathlib import Path

from factor_workbench import load_market_data_csv, resolve_factors, run_backtest


SAMPLE_INPUT = (
    Path(__file__).resolve().parents[1] / "data" / "input" / "sample_factor_data.csv"
)


def test_load_market_data_csv_standardizes_core_columns():
    data = load_market_data_csv(SAMPLE_INPUT)

    assert "Ticker" in data.columns
    assert "Year" in data.columns
    assert "Ending Price" in data.columns
    assert "Next_Year_Return" in data.columns
    assert sorted(data["Year"].unique().tolist()) == [2020, 2021, 2022]


def test_run_backtest_returns_expected_shape():
    data = load_market_data_csv(SAMPLE_INPUT)
    factors = resolve_factors(["6-Mo Momentum %", "ROE using 9/30 Data"])

    results = run_backtest(
        data,
        factors,
        start_year=2020,
        end_year=2023,
        initial_aum=100000.0,
        top_pct=34.0,
    )

    assert results["final_value"] > 0
    assert len(results["yearly_returns"]) == 3
    assert len(results["years"]) == 4
    assert len(results["portfolio_values"]) == 4
    assert len(results["benchmark_returns"]) == 3
    assert len(results["yearly_comparisons"]) == 3
    assert results["holdings"]
