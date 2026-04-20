class Portfolio:
    def __init__(self, name: str, investments: list[dict] | None = None):
        self.name = name
        self.investments = investments or []

    def add_investment(
        self,
        ticker: str,
        shares: float,
        entry_price: float,
        factor_name: str,
        rebalance_year: int,
    ) -> None:
        self.investments.append(
            {
                "ticker": ticker,
                "number_of_shares": shares,
                "entry_price": entry_price,
                "factor_name": factor_name,
                "rebalance_year": rebalance_year,
            }
        )

    def present_value(self) -> float:
        return sum(
            investment["number_of_shares"] * investment["entry_price"]
            for investment in self.investments
        )
