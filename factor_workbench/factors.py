from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class FactorDefinition:
    name: str
    column_name: str
    higher_is_better: bool = True
    thesis: str = ""


AVAILABLE_FACTORS: dict[str, FactorDefinition] = {
    "ROE using 9/30 Data": FactorDefinition(
        name="ROE using 9/30 Data",
        column_name="ROE using 9/30 Data",
        higher_is_better=True,
        thesis="Higher return on equity signals stronger profitability on shareholder capital.",
    ),
    "ROA using 9/30 Data": FactorDefinition(
        name="ROA using 9/30 Data",
        column_name="ROA using 9/30 Data",
        higher_is_better=True,
        thesis="Higher return on assets signals stronger operating efficiency.",
    ),
    "12-Mo Momentum %": FactorDefinition(
        name="12-Mo Momentum %",
        column_name="12-Mo Momentum %",
        higher_is_better=True,
        thesis="Recent winners often continue to outperform in the near term.",
    ),
    "6-Mo Momentum %": FactorDefinition(
        name="6-Mo Momentum %",
        column_name="6-Mo Momentum %",
        higher_is_better=True,
        thesis="Intermediate-term momentum is a common research starting point.",
    ),
    "1-Mo Momentum %": FactorDefinition(
        name="1-Mo Momentum %",
        column_name="1-Mo Momentum %",
        higher_is_better=True,
        thesis="Short-term momentum captures very recent trend persistence.",
    ),
    "Price to Book Using 9/30 Data": FactorDefinition(
        name="Price to Book Using 9/30 Data",
        column_name="Price to Book Using 9/30 Data",
        higher_is_better=False,
        thesis="Lower price-to-book is typically more attractive for value research.",
    ),
    "Next FY Earns/P": FactorDefinition(
        name="Next FY Earns/P",
        column_name="Next FY Earns/P",
        higher_is_better=True,
        thesis="Higher earnings yield suggests cheaper forward earnings valuation.",
    ),
    "1-Yr Price Vol %": FactorDefinition(
        name="1-Yr Price Vol %",
        column_name="1-Yr Price Vol %",
        higher_is_better=False,
        thesis="Lower realized volatility can be preferable in lower-risk portfolios.",
    ),
    "Accruals/Assets": FactorDefinition(
        name="Accruals/Assets",
        column_name="Accruals/Assets",
        higher_is_better=False,
        thesis="Lower accruals can indicate higher earnings quality.",
    ),
    "ROA %": FactorDefinition(
        name="ROA %",
        column_name="ROA %",
        higher_is_better=True,
        thesis="Higher ROA percent signals stronger operating performance.",
    ),
    "1-Yr Asset Growth %": FactorDefinition(
        name="1-Yr Asset Growth %",
        column_name="1-Yr Asset Growth %",
        higher_is_better=True,
        thesis="Asset growth can proxy for business expansion.",
    ),
    "1-Yr CapEX Growth %": FactorDefinition(
        name="1-Yr CapEX Growth %",
        column_name="1-Yr CapEX Growth %",
        higher_is_better=True,
        thesis="CapEx growth can indicate reinvestment and expansion.",
    ),
    "Book/Price": FactorDefinition(
        name="Book/Price",
        column_name="Book/Price",
        higher_is_better=True,
        thesis="Higher book-to-price aligns directly with a value tilt.",
    ),
}


def resolve_factors(names: Iterable[str]) -> list[FactorDefinition]:
    missing = [name for name in names if name not in AVAILABLE_FACTORS]
    if missing:
        available = ", ".join(sorted(AVAILABLE_FACTORS))
        raise KeyError(f"Unknown factors: {missing}. Available factors: {available}")
    return [AVAILABLE_FACTORS[name] for name in names]
