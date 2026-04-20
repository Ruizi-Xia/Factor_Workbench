import math
from typing import Iterable

import numpy as np
import pandas as pd

from .benchmarks import get_benchmark_series
from .factors import FactorDefinition
from .market import MarketSlice, validate_backtest_data
from .portfolio import Portfolio


def normalize_series(
    series: pd.Series,
    *,
    higher_is_better: bool = True,
    winsorize_pct: float = 0.005,
) -> pd.Series:
    normalized = series.astype(float).copy()

    if winsorize_pct > 0:
        lower = normalized.quantile(winsorize_pct)
        upper = normalized.quantile(1 - winsorize_pct)
        normalized = normalized.clip(lower=lower, upper=upper)

    if not higher_is_better:
        normalized = -normalized

    std = normalized.std(skipna=True)
    mean = normalized.mean(skipna=True)
    if pd.isna(std) or std == 0:
        return normalized - mean
    return (normalized - mean) / std


def build_factor_portfolio(
    factor: FactorDefinition,
    aum: float,
    market: MarketSlice,
    *,
    top_pct: float = 10.0,
    which: str = "top",
    use_market_cap_weight: bool = False,
) -> Portfolio:
    if factor.column_name not in market.stocks.columns:
        return Portfolio(name=f"{factor.name}_{market.year}")

    raw_series = pd.to_numeric(market.stocks[factor.column_name], errors="coerce")
    scored = normalize_series(raw_series, higher_is_better=factor.higher_is_better)
    scored = scored.dropna()

    if scored.empty:
        return Portfolio(name=f"{factor.name}_{market.year}")

    ranked = scored.sort_values(ascending=False)
    selection_size = max(1, math.floor(len(ranked) * (top_pct / 100.0)))
    selected = ranked.head(selection_size) if which == "top" else ranked.tail(selection_size)

    portfolio = Portfolio(name=f"{factor.name}_{market.year}")
    selected_tickers = [ticker for ticker in selected.index if market.get_price(ticker) is not None]
    if not selected_tickers:
        return portfolio

    if use_market_cap_weight and "Market Capitalization" in market.stocks.columns:
        caps = pd.to_numeric(
            market.stocks.loc[selected_tickers, "Market Capitalization"],
            errors="coerce",
        ).dropna()
        caps = caps[caps > 0]
        if not caps.empty:
            cap_sum = float(caps.sum())
            for ticker, cap in caps.items():
                price = market.get_price(ticker)
                if price is None:
                    continue
                position_value = aum * (float(cap) / cap_sum)
                portfolio.add_investment(
                    ticker=ticker,
                    shares=position_value / price,
                    entry_price=price,
                    factor_name=factor.name,
                    rebalance_year=market.year,
                )
            return portfolio

    equal_weight = aum / len(selected_tickers)
    for ticker in selected_tickers:
        price = market.get_price(ticker)
        if price is None:
            continue
        portfolio.add_investment(
            ticker=ticker,
            shares=equal_weight / price,
            entry_price=price,
            factor_name=factor.name,
            rebalance_year=market.year,
        )
    return portfolio


def calculate_growth(portfolios: Iterable[Portfolio], market: MarketSlice) -> tuple[float, float, float]:
    total_weighted_return = 0.0
    total_start_value = 0.0

    for portfolio in portfolios:
        for investment in portfolio.investments:
            ticker = investment["ticker"]
            start_value = investment["number_of_shares"] * investment["entry_price"]
            total_start_value += start_value

            try:
                next_year_return = market.stocks.loc[ticker, "Next_Year_Return"]
            except KeyError:
                next_year_return = 0.0

            if isinstance(next_year_return, pd.Series):
                next_year_return = (
                    float(next_year_return.dropna().iloc[0])
                    if not next_year_return.dropna().empty
                    else 0.0
                )
            else:
                next_year_return = float(next_year_return)

            total_weighted_return += start_value * (next_year_return / 100.0)

    growth = total_weighted_return / total_start_value if total_start_value > 0 else 0.0
    total_end_value = total_start_value * (1 + growth)
    return growth, total_start_value, total_end_value


def calculate_information_ratio(portfolio_returns: list[float], benchmark_returns_pct: list[float]) -> float | None:
    active_returns = np.array(portfolio_returns) - (np.array(benchmark_returns_pct) / 100.0)
    tracking_error = np.std(active_returns, ddof=1)
    if np.isnan(tracking_error) or tracking_error == 0:
        return None
    return float(np.mean(active_returns) / tracking_error)


def _calculate_max_drawdown(values: list[float]) -> float:
    series = np.array(values, dtype=float)
    peak = np.maximum.accumulate(series)
    return float(np.min((series - peak) / peak))


def _calculate_beta(portfolio_returns: np.ndarray, benchmark_returns: np.ndarray) -> float | None:
    if len(portfolio_returns) < 3:
        return None
    coefficients = np.polyfit(benchmark_returns, portfolio_returns, 1)
    return float(coefficients[0])


def run_backtest(
    data: pd.DataFrame,
    factors: list[FactorDefinition],
    *,
    start_year: int,
    end_year: int,
    initial_aum: float = 1.0,
    benchmark_index: int = 1,
    top_pct: float = 10.0,
    which: str = "top",
    use_market_cap_weight: bool = False,
    factor_directions: dict[str, str] | None = None,
) -> dict:
    if not factors:
        raise ValueError("At least one factor is required to run a backtest.")

    factor_columns = [factor.column_name for factor in factors]
    validate_backtest_data(data, factor_columns)

    aum = float(initial_aum)
    years = [start_year]
    portfolio_values = [aum]
    portfolio_returns: list[float] = []
    holdings_records: list[dict] = []

    for year in range(start_year, end_year):
        year_slice = data.loc[data["Year"] == year].copy()
        market = MarketSlice(year_slice, year)
        yearly_portfolios: list[Portfolio] = []

        for factor in factors:
            factor_which = factor_directions.get(factor.column_name, which) if factor_directions else which
            factor_portfolio = build_factor_portfolio(
                factor=factor,
                aum=aum / len(factors),
                market=market,
                top_pct=top_pct,
                which=factor_which,
                use_market_cap_weight=use_market_cap_weight,
            )
            yearly_portfolios.append(factor_portfolio)
            holdings_records.extend(factor_portfolio.investments)

        growth, total_start_value, total_end_value = calculate_growth(yearly_portfolios, market)
        aum = total_end_value
        years.append(year + 1)
        portfolio_values.append(aum)
        portfolio_returns.append(growth)

    rf_rates = np.array(get_benchmark_series(4, start_year, end_year), dtype=float)
    benchmark_returns_pct = get_benchmark_series(benchmark_index, start_year + 1, end_year + 1)
    benchmark_returns = np.array(benchmark_returns_pct, dtype=float) / 100.0
    growth_returns = np.array(get_benchmark_series(2, start_year + 1, end_year + 1), dtype=float) / 100.0
    value_returns = np.array(get_benchmark_series(3, start_year + 1, end_year + 1), dtype=float) / 100.0
    portfolio_returns_np = np.array(portfolio_returns, dtype=float)

    excess_portfolio = portfolio_returns_np - rf_rates
    excess_benchmark = benchmark_returns - rf_rates
    excess_growth = growth_returns - rf_rates
    excess_value = value_returns - rf_rates

    def sharpe(excess_returns: np.ndarray) -> float:
        volatility = np.std(excess_returns, ddof=1)
        if np.isnan(volatility) or volatility == 0:
            return 0.0
        return float(np.mean(excess_returns) / volatility)

    benchmark_path = [initial_aum]
    for benchmark_return in benchmark_returns:
        benchmark_path.append(benchmark_path[-1] * (1 + float(benchmark_return)))

    yearly_comparisons = []
    wins = 0
    for index, year in enumerate(years[1:]):
        portfolio_return = float(portfolio_returns_np[index])
        benchmark_return = float(benchmark_returns[index])
        win = portfolio_return > benchmark_return
        wins += int(win)
        yearly_comparisons.append(
            {
                "year": year,
                "portfolio_return_pct": portfolio_return * 100,
                "benchmark_return_pct": benchmark_return * 100,
                "growth_benchmark_return_pct": float(growth_returns[index]) * 100,
                "value_benchmark_return_pct": float(value_returns[index]) * 100,
                "win_vs_benchmark": win,
            }
        )

    return {
        "final_value": aum,
        "years": years,
        "portfolio_values": portfolio_values,
        "yearly_returns": portfolio_returns,
        "benchmark_returns": benchmark_returns_pct,
        "yearly_comparisons": yearly_comparisons,
        "holdings": holdings_records,
        "sharpe_portfolio": sharpe(excess_portfolio),
        "sharpe_benchmark": sharpe(excess_benchmark),
        "sharpe_growth": sharpe(excess_growth),
        "sharpe_value": sharpe(excess_value),
        "max_drawdown_portfolio": _calculate_max_drawdown(portfolio_values),
        "max_drawdown_benchmark": _calculate_max_drawdown(benchmark_path),
        "information_ratio": calculate_information_ratio(portfolio_returns, benchmark_returns_pct),
        "portfolio_beta": _calculate_beta(excess_portfolio, excess_benchmark),
        "win_rate": wins / len(portfolio_returns) if portfolio_returns else 0.0,
    }
