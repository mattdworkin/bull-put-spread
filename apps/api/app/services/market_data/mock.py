import math
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.schemas import OptionContract, UnderlyingQuote


class MockMarketDataProvider:
    def __init__(self, spot_price: Decimal = Decimal("5300")) -> None:
        self.spot_price = spot_price

    def get_underlying_price(self, symbol: str) -> UnderlyingQuote:
        self._validate_symbol(symbol)
        now = datetime.now(timezone.utc)
        return UnderlyingQuote(
            symbol="SPX",
            price=self.spot_price,
            bid=self.spot_price - Decimal("0.50"),
            ask=self.spot_price + Decimal("0.50"),
            last_updated=now,
        )

    def get_option_chain(self, symbol: str) -> list[OptionContract]:
        self._validate_symbol(symbol)
        now = datetime.now(timezone.utc)
        expirations = [
            (38, "PM"),
            (45, "PM"),
            (45, "AM"),
            (52, "PM"),
            (63, "PM"),
        ]
        chain: list[OptionContract] = []
        for dte, expiration_type in expirations:
            expiration = date.today() + timedelta(days=dte)
            for strike_int in range(4500, 5351, 25):
                strike = Decimal(str(strike_int))
                chain.append(self._build_put(expiration, expiration_type, dte, strike, now))
        return chain

    def _build_put(
        self,
        expiration: date,
        expiration_type: str,
        dte: int,
        strike: Decimal,
        now: datetime,
    ) -> OptionContract:
        price, delta, theta, vega, gamma = self._black_scholes_put(strike, dte)
        quote_width = max(Decimal("0.10"), min(Decimal("1.20"), price * Decimal("0.025")))
        bid = max(Decimal("0.05"), price - quote_width / Decimal("2"))
        ask = price + quote_width / Decimal("2")
        abs_delta = abs(delta)
        volume = int(80 + float(abs_delta) * 5000)
        open_interest = int(250 + float(abs_delta) * 25000)
        symbol_root = "SPXW" if expiration_type == "PM" else "SPX"
        contract_id = f"MOCK-{symbol_root}-{expiration:%Y%m%d}-P-{strike}"
        return OptionContract(
            symbol=f"{symbol_root} {expiration:%Y-%m-%d} P{strike}",
            underlying="SPX",
            expiration=expiration,
            expiration_type=expiration_type,  # type: ignore[arg-type]
            dte=dte,
            strike=strike,
            option_type="PUT",
            bid=bid.quantize(Decimal("0.01")),
            ask=ask.quantize(Decimal("0.01")),
            mid=price.quantize(Decimal("0.01")),
            delta=delta.quantize(Decimal("0.0001")),
            theta=theta.quantize(Decimal("0.0001")),
            vega=vega.quantize(Decimal("0.0001")),
            gamma=gamma.quantize(Decimal("0.000001")),
            volume=volume,
            open_interest=open_interest,
            broker_contract_id=contract_id,
            last_updated=now,
        )

    def _black_scholes_put(self, strike: Decimal, dte: int) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal]:
        s = float(self.spot_price)
        k = float(strike)
        t = max(dte, 1) / 365.0
        r = 0.045
        sigma = 0.30
        d1 = (math.log(s / k) + (r + sigma * sigma / 2) * t) / (sigma * math.sqrt(t))
        d2 = d1 - sigma * math.sqrt(t)
        nd1 = self._norm_cdf(-d1)
        nd2 = self._norm_cdf(-d2)
        put_price = k * math.exp(-r * t) * nd2 - s * nd1
        delta = self._norm_cdf(d1) - 1
        gamma = math.exp(-d1 * d1 / 2) / (s * sigma * math.sqrt(2 * math.pi * t))
        vega = s * math.exp(-d1 * d1 / 2) * math.sqrt(t) / math.sqrt(2 * math.pi) / 100
        theta = -max(0.01, put_price / max(dte, 1)) / 10
        return (
            Decimal(str(max(0.05, put_price))),
            Decimal(str(delta)),
            Decimal(str(theta)),
            Decimal(str(vega)),
            Decimal(str(gamma)),
        )

    @staticmethod
    def _norm_cdf(value: float) -> float:
        return 0.5 * (1 + math.erf(value / math.sqrt(2)))

    @staticmethod
    def _validate_symbol(symbol: str) -> None:
        if symbol.upper() != "SPX":
            raise ValueError("MockMarketDataProvider only supports SPX")
