from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from app.schemas import BullPutSpreadCandidate, OptionContract
from app.services.calculations import (
    calculate_breakeven,
    calculate_distance_to_short_strike_pct,
    calculate_max_loss,
    calculate_max_profit,
    calculate_net_delta,
    calculate_return_on_risk,
    is_quote_stale,
    money,
    ratio,
    to_decimal,
)


@dataclass(frozen=True)
class ScannerConfig:
    min_dte: int = 35
    max_dte: int = 55
    target_dte: int = 45
    allowed_expiration_types: tuple[str, ...] = ("PM",)
    target_short_delta_min: Decimal = Decimal("-0.20")
    target_short_delta_max: Decimal = Decimal("-0.10")
    spread_widths: tuple[Decimal, ...] = (Decimal("25"), Decimal("50"), Decimal("100"))
    min_credit_pct_of_width: Decimal = Decimal("0.20")
    min_return_on_risk: Decimal = Decimal("0.08")
    quote_stale_minutes: int = 15
    allow_unknown_expiration_type: bool = False


class BullPutSpreadScanner:
    def scan(
        self,
        symbol: str,
        option_chain: list[OptionContract],
        spot_price: Decimal,
        config: ScannerConfig | None = None,
    ) -> list[BullPutSpreadCandidate]:
        config = config or ScannerConfig()
        now = datetime.now(timezone.utc)
        puts = [
            option
            for option in option_chain
            if option.underlying == symbol.upper()
            and option.option_type == "PUT"
            and self._option_is_usable(option, config, now)
        ]
        puts = [option for option in puts if config.min_dte <= option.dte <= config.max_dte]
        puts = [
            option
            for option in puts
            if option.expiration_type in config.allowed_expiration_types
            or (option.expiration_type == "UNKNOWN" and config.allow_unknown_expiration_type)
        ]
        if not puts:
            return []

        closest_dte_distance = min(abs(option.dte - config.target_dte) for option in puts)
        target_expirations = {
            option.expiration for option in puts if abs(option.dte - config.target_dte) == closest_dte_distance
        }
        puts = [option for option in puts if option.expiration in target_expirations]
        lookup = {(option.expiration, option.strike): option for option in puts}
        candidates: list[BullPutSpreadCandidate] = []

        for short_put in sorted(puts, key=lambda option: option.strike, reverse=True):
            if short_put.delta is None:
                continue
            if not (config.target_short_delta_min <= short_put.delta <= config.target_short_delta_max):
                continue
            for width in config.spread_widths:
                long_strike = short_put.strike - width
                long_put = lookup.get((short_put.expiration, long_strike))
                if long_put is None or long_put.delta is None:
                    continue
                if abs(long_put.delta) >= abs(short_put.delta):
                    continue
                candidate = self._build_candidate(short_put, long_put, spot_price, config)
                if candidate is not None:
                    candidates.append(candidate)

        return sorted(candidates, key=lambda candidate: candidate.total_score, reverse=True)

    def _build_candidate(
        self,
        short_put: OptionContract,
        long_put: OptionContract,
        spot_price: Decimal,
        config: ScannerConfig,
    ) -> BullPutSpreadCandidate | None:
        if short_put.mid is None or long_put.mid is None:
            return None
        width = short_put.strike - long_put.strike
        if width <= 0:
            return None
        credit_mid = money(short_put.mid - long_put.mid)
        credit_bid = money((short_put.bid or Decimal("0")) - (long_put.ask or Decimal("0")))
        credit_ask = money((short_put.ask or Decimal("0")) - (long_put.bid or Decimal("0")))
        if credit_mid <= 0 or credit_bid <= 0:
            return None

        max_profit = calculate_max_profit(credit_mid)
        max_loss = calculate_max_loss(width, credit_mid)
        if max_loss <= 0:
            return None
        breakeven = calculate_breakeven(short_put.strike, credit_mid)
        return_on_risk = calculate_return_on_risk(max_profit, max_loss)
        if credit_mid / width < config.min_credit_pct_of_width:
            return None
        if return_on_risk < config.min_return_on_risk:
            return None
        net_delta = calculate_net_delta(short_put.delta or Decimal("0"), long_put.delta or Decimal("0"))
        distance_pct = calculate_distance_to_short_strike_pct(spot_price, short_put.strike)
        liquidity_score = self._liquidity_score(short_put, long_put)
        risk_score = min(Decimal("100"), ratio((credit_mid / width) / config.min_credit_pct_of_width) * Decimal("100"))
        total_score = self._total_score(
            short_delta=short_put.delta or Decimal("0"),
            return_on_risk=return_on_risk,
            liquidity_score=liquidity_score,
            distance_pct=distance_pct,
            dte=short_put.dte,
            width=width,
            config=config,
        )
        warnings = self._warnings(short_put, long_put, width, credit_mid, return_on_risk, config)
        return BullPutSpreadCandidate(
            underlying="SPX",
            expiration=short_put.expiration,
            expiration_type=short_put.expiration_type,
            dte=short_put.dte,
            short_put=short_put,
            long_put=long_put,
            width=width,
            credit_mid=credit_mid,
            credit_bid=credit_bid,
            credit_ask=credit_ask,
            max_profit=max_profit,
            max_loss=max_loss,
            breakeven=breakeven,
            return_on_risk=return_on_risk,
            short_delta=short_put.delta or Decimal("0"),
            net_delta=net_delta,
            distance_to_short_strike_pct=distance_pct,
            liquidity_score=liquidity_score,
            risk_score=risk_score,
            total_score=total_score,
            warnings=warnings,
        )

    def _option_is_usable(self, option: OptionContract, config: ScannerConfig, now: datetime) -> bool:
        if option.delta is None or option.bid is None or option.ask is None or option.mid is None:
            return False
        if option.bid < 0 or option.ask <= 0 or option.bid > option.ask:
            return False
        if option.expiration_type == "UNKNOWN" and not config.allow_unknown_expiration_type:
            return False
        if is_quote_stale(option.last_updated, config.quote_stale_minutes, now):
            return False
        return True

    def _liquidity_score(self, short_put: OptionContract, long_put: OptionContract) -> Decimal:
        short_mid = max(short_put.mid or Decimal("0.01"), Decimal("0.01"))
        long_mid = max(long_put.mid or Decimal("0.01"), Decimal("0.01"))
        short_width = (short_put.ask or Decimal("0")) - (short_put.bid or Decimal("0"))
        long_width = (long_put.ask or Decimal("0")) - (long_put.bid or Decimal("0"))
        relative_width = ((short_width / short_mid) + (long_width / long_mid)) / Decimal("2")
        quote_score = max(Decimal("0"), Decimal("100") - relative_width * Decimal("500"))
        volume_score = min(
            Decimal("100"),
            Decimal((short_put.volume or 0) + (long_put.volume or 0)) / Decimal("20"),
        )
        oi_score = min(
            Decimal("100"),
            Decimal((short_put.open_interest or 0) + (long_put.open_interest or 0)) / Decimal("100"),
        )
        return ratio(quote_score * Decimal("0.50") + volume_score * Decimal("0.25") + oi_score * Decimal("0.25"))

    def _total_score(
        self,
        short_delta: Decimal,
        return_on_risk: Decimal,
        liquidity_score: Decimal,
        distance_pct: Decimal,
        dte: int,
        width: Decimal,
        config: ScannerConfig,
    ) -> Decimal:
        midpoint = (abs(config.target_short_delta_min) + abs(config.target_short_delta_max)) / Decimal("2")
        band = max(Decimal("0.01"), (abs(config.target_short_delta_min) - abs(config.target_short_delta_max)) / 2)
        delta_fit = max(Decimal("0"), Decimal("100") - (abs(abs(short_delta) - midpoint) / band) * Decimal("100"))
        ror_score = min(Decimal("100"), (return_on_risk / Decimal("0.15")) * Decimal("100"))
        distance_score = min(Decimal("100"), max(Decimal("0"), (distance_pct / Decimal("10")) * Decimal("100")))
        dte_score = max(Decimal("0"), Decimal("100") - Decimal(abs(dte - config.target_dte)) * Decimal("5"))
        width_score = {Decimal("50"): Decimal("100"), Decimal("25"): Decimal("80"), Decimal("100"): Decimal("70")}.get(
            width, Decimal("50")
        )
        total = (
            delta_fit * Decimal("0.30")
            + ror_score * Decimal("0.20")
            + liquidity_score * Decimal("0.20")
            + distance_score * Decimal("0.15")
            + dte_score * Decimal("0.10")
            + width_score * Decimal("0.05")
        )
        return ratio(min(Decimal("100"), max(Decimal("0"), total)))

    def _warnings(
        self,
        short_put: OptionContract,
        long_put: OptionContract,
        width: Decimal,
        credit_mid: Decimal,
        return_on_risk: Decimal,
        config: ScannerConfig,
    ) -> list[str]:
        warnings: list[str] = []
        if credit_mid / width < config.min_credit_pct_of_width:
            warnings.append("credit below preferred percentage of spread width")
        if return_on_risk < config.min_return_on_risk:
            warnings.append("return on risk below preferred threshold")
        for label, option in (("short", short_put), ("long", long_put)):
            if option.mid and option.ask is not None and option.bid is not None:
                if (option.ask - option.bid) / option.mid > Decimal("0.15"):
                    warnings.append(f"{label} leg quote is wide")
        return warnings
