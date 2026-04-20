from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


STANDARD_COLUMN_MAP = {
    "Security_Name": "Security Name",
    "Ticker-Region": "Ticker-Region",
    "Russell_2000_Port_Weight": "Russell 2000 Port. Weight",
    "Ending_Price": "Ending Price",
    "Market_Capitalization": "Market Capitalization",
    "FactSet_Industry": "FactSet Industry",
    "Scotts_Sector_5": "Scott's Sector (5)",
    "ROE_using_9-30_Data": "ROE using 9/30 Data",
    "ROA_using_9-30_Data": "ROA using 9/30 Data",
    "Price_to_Book_Using_9-30_Data": "Price to Book Using 9/30 Data",
    "Next_FY_Earns-P": "Next FY Earns/P",
    "12-Mo_Momentum": "12-Mo Momentum %",
    "6-Mo_Momentum": "6-Mo Momentum %",
    "1-Mo_Momentum": "1-Mo Momentum %",
    "1-Yr_Price_Vol": "1-Yr Price Vol %",
    "Accruals-Assets": "Accruals/Assets",
    "ROA": "ROA %",
    "1-Yr_Asset_Growth": "1-Yr Asset Growth %",
    "1-Yr_CapEX_Growth": "1-Yr CapEX Growth %",
    "Book-Price": "Book/Price",
    "Next-Years_Return": "Next_Year_Return",
}


NUMERIC_COLUMNS = {
    "Ending Price",
    "Market Capitalization",
    "ROE using 9/30 Data",
    "ROA using 9/30 Data",
    "12-Mo Momentum %",
    "6-Mo Momentum %",
    "1-Mo Momentum %",
    "Price to Book Using 9/30 Data",
    "Next FY Earns/P",
    "1-Yr Price Vol %",
    "Accruals/Assets",
    "ROA %",
    "1-Yr Asset Growth %",
    "1-Yr CapEX Growth %",
    "Book/Price",
    "Next_Year_Return",
}


def standardize_columns(data: pd.DataFrame) -> pd.DataFrame:
    frame = data.copy()
    frame.columns = frame.columns.str.strip()
    frame = frame.loc[:, ~frame.columns.duplicated(keep="first")]
    frame = frame.rename(columns=STANDARD_COLUMN_MAP)

    if "Ticker" not in frame.columns and "Ticker-Region" in frame.columns:
        frame["Ticker"] = frame["Ticker-Region"].astype(str).str.split("-").str[0].str.strip()

    if "Ticker-Region" not in frame.columns and "Ticker" in frame.columns:
        frame["Ticker-Region"] = frame["Ticker"].astype(str) + "-UNSPECIFIED"

    if "Year" not in frame.columns and "Date" in frame.columns:
        frame["Year"] = pd.to_datetime(frame["Date"]).dt.year

    for column in sorted(NUMERIC_COLUMNS.intersection(frame.columns)):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    if "Date" in frame.columns:
        frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")

    frame = frame.replace({"--": np.nan, "N/A": np.nan, "#N/A": np.nan, "": np.nan})
    return frame


def validate_backtest_data(data: pd.DataFrame, factor_columns: list[str]) -> None:
    required_columns = {"Ticker", "Year", "Ending Price", "Next_Year_Return", *factor_columns}
    missing = sorted(column for column in required_columns if column not in data.columns)
    if missing:
        raise ValueError(f"Input data is missing required columns: {missing}")


def load_market_data_csv(path: str | Path) -> pd.DataFrame:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    data = pd.read_csv(file_path)
    standardized = standardize_columns(data)
    missing_core = [
        column
        for column in ("Ticker", "Year", "Ending Price", "Next_Year_Return")
        if column not in standardized.columns
    ]
    if missing_core:
        raise ValueError(f"Input file is missing required base columns: {missing_core}")
    standardized = standardized.drop_duplicates().copy()
    standardized = standardized[
        standardized["Ticker"].notna()
        & standardized["Year"].notna()
        & standardized["Ending Price"].notna()
        & (standardized["Ending Price"] > 0)
    ].copy()
    standardized["Year"] = standardized["Year"].astype(int)
    standardized["Next_Year_Return"] = standardized["Next_Year_Return"].fillna(0.0)
    return standardized


@dataclass
class MarketSlice:
    stocks: pd.DataFrame
    year: int

    def __post_init__(self) -> None:
        frame = self.stocks.copy()
        frame = frame.loc[:, ~frame.columns.duplicated(keep="first")]
        if "Ticker" not in frame.columns and "Ticker-Region" in frame.columns:
            frame["Ticker"] = frame["Ticker-Region"].astype(str).str.split("-").str[0].str.strip()
        self.stocks = frame.set_index("Ticker", drop=False)

    def get_price(self, ticker: str) -> float | None:
        try:
            price = self.stocks.loc[ticker, "Ending Price"]
        except KeyError:
            return None

        if isinstance(price, pd.Series):
            price = price.dropna().iloc[0] if not price.dropna().empty else np.nan

        if pd.isna(price) or float(price) <= 0:
            return None

        return float(price)
