from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator
from zoneinfo import ZoneInfo


class TrendBias(str, Enum):
    STRONG_BULL = "STRONG_BULL"
    MILD_BULL = "MILD_BULL"
    NEUTRAL = "NEUTRAL"
    MILD_BEAR = "MILD_BEAR"
    STRONG_BEAR = "STRONG_BEAR"


class MarketRegime(str, Enum):
    HIGH_VOL = "HIGH_VOL"
    NORMAL = "NORMAL"
    LOW_VOL = "LOW_VOL"


class EVVerdict(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    MARGINAL = "MARGINAL"
    SKIP = "SKIP"
    NO_SETUP = "NO_SETUP"


class DhanOptionLeg(BaseModel):
    ltp: Annotated[float, Field(gt=0)]
    bid: Annotated[float, Field(ge=0)]
    ask: Annotated[float, Field(ge=0)]
    oi: Annotated[int, Field(ge=0)]
    delta_oi: int
    volume: Annotated[int, Field(ge=0)]
    iv: Annotated[float, Field(ge=0, le=500)]
    delta: Annotated[float, Field(ge=-1, le=1)]
    gamma: Annotated[float, Field(ge=0)]
    theta: float
    vega: Annotated[float, Field(ge=0)]
    fetched_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=ZoneInfo("Asia/Kolkata"))
    )

    @model_validator(mode="after")
    def validate_spread_and_liquidity(self) -> "DhanOptionLeg":
        if self.bid > self.ask:
            raise ValueError(f"bid {self.bid} > ask {self.ask}")
        spread_pct = (self.ask - self.bid) / self.ltp * 100 if self.ltp > 0 else 0
        if spread_pct > 20:
            raise ValueError(f"Spread {spread_pct:.1f}% > 20% — illiquid, skip strike")
        return self

    @property
    def mid_price(self) -> float:
        return (self.bid + self.ask) / 2 if (self.bid or self.ask) else self.ltp


class DhanOptionChainResponse(BaseModel):
    underlying: Annotated[float, Field(gt=0)]
    expiry: date
    pcr: Annotated[float, Field(ge=0, le=10)]
    atm: int
    chain: dict[int, tuple[DhanOptionLeg, DhanOptionLeg]]
    source: Literal["dhan_api", "redis_cache"]
    fetched_at: datetime

    @field_validator("chain")
    @classmethod
    def min_chain_depth(cls, v: dict[int, tuple[DhanOptionLeg, DhanOptionLeg]]):
        if len(v) < 10:
            raise ValueError(f"Only {len(v)} strikes — chain too thin")
        return v


class NSEContractSpec(BaseModel):
    lot_size: int
    tick_size: float = 0.05
    updated: datetime

    @field_validator("lot_size")
    @classmethod
    def valid_lot(cls, v: int) -> int:
        if v not in [25, 50, 75]:
            raise ValueError(
                f"Lot {v} not in SEBI-known set — verify NSE circular"
            )
        return v


class RiskFreeRate(BaseModel):
    rate: Annotated[float, Field(ge=0.0, le=0.25)]
    source: Literal["nse_tbill", "tavily", "fallback"]
    fetched_at: datetime
    is_stale: bool = False

    @model_validator(mode="after")
    def check_staleness(self) -> "RiskFreeRate":
        self.is_stale = (
            datetime.now(tz=self.fetched_at.tzinfo) - self.fetched_at
        ).total_seconds() > 86400
        return self


class TimeToExpiry(BaseModel):
    expiry: date
    calendar_days: int
    trading_days: int
    hours_remaining: float = 0.0
    t_in_years: float = 0.0
    is_expiry_day: bool = False
    session_type: Literal["scalp", "intraday", "swing"] = "swing"

    @model_validator(mode="after")
    def compute(self) -> "TimeToExpiry":
        ist = ZoneInfo("Asia/Kolkata")
        now = datetime.now(tz=ist)
        close = datetime(
            self.expiry.year,
            self.expiry.month,
            self.expiry.day,
            15,
            30,
            tzinfo=ist,
        )
        self.hours_remaining = max((close - now).total_seconds() / 3600, 0)
        self.t_in_years = self.hours_remaining / 8760
        self.is_expiry_day = self.calendar_days == 0
        if self.calendar_days <= 0:
            self.session_type = "scalp"
        elif self.calendar_days <= 7:
            self.session_type = "intraday"
        else:
            self.session_type = "swing"
        return self


class ExpectedMoveOutput(BaseModel):
    spot: float
    em_1sigma: float
    em_exact: float
    em_upper: float = 0.0
    em_lower: float = 0.0
    ce_profit_zone: tuple[float, float] = (0.0, 0.0)
    pe_profit_zone: tuple[float, float] = (0.0, 0.0)
    tte: TimeToExpiry

    @model_validator(mode="after")
    def build_zones(self) -> "ExpectedMoveOutput":
        em = self.em_1sigma
        self.em_upper = self.spot + em
        self.em_lower = self.spot - em
        self.ce_profit_zone = (self.spot + em, self.spot + 2 * em)
        self.pe_profit_zone = (self.spot - 2 * em, self.spot - em)
        return self


class CandidateStrike(BaseModel):
    strike: int
    option_type: Literal["CE", "PE"]
    ltp: float
    mid_entry: float
    breakeven: float = 0.0
    pop: float = 0.0
    delta: float
    theta_per_day: float
    theta_survival_d: float = 0.0
    iv_rank: float
    is_in_profit_zone: bool = False
    ev_pre: float = 0.0
    is_liquid: bool = False

    @model_validator(mode="after")
    def compute_breakeven(self) -> "CandidateStrike":
        if self.option_type == "CE":
            self.breakeven = self.strike + self.mid_entry
            self.pop = 1 - abs(self.delta)
        else:
            self.breakeven = self.strike - self.mid_entry
            self.pop = abs(self.delta)
        self.theta_survival_d = (
            abs(self.ltp / self.theta_per_day) if self.theta_per_day != 0 else 99
        )
        return self


class ExtractedMarketEvent(BaseModel):
    event_type: Literal[
        "RBI_POLICY",
        "CPI_DATA",
        "WPI_DATA",
        "FED_MEETING",
        "UNION_BUDGET",
        "FNO_BAN",
        "EARNINGS",
        "OTHER",
    ]
    event_date: Optional[date]
    days_until: Optional[int] = None
    is_imminent: bool = False
    ci_impact: float = 0.0
    source_url: str
    llm_confidence: Annotated[float, Field(ge=0, le=1)]

    @model_validator(mode="after")
    def compute(self) -> "ExtractedMarketEvent":
        if self.event_date:
            self.days_until = (self.event_date - date.today()).days
            self.is_imminent = 0 <= self.days_until <= 2
            self.ci_impact = -10.0 if self.is_imminent else +10.0
        return self


class NSEFIIData(BaseModel):
    data_date: date
    fii_long_pct: Annotated[float, Field(ge=0, le=100)]
    fii_net_futures: float
    dii_net_cash: float
    is_provisional: bool = False

    @property
    def confidence_weight(self) -> float:
        return 12.0 if self.data_date == date.today() else 4.0


class AddonSignal(BaseModel):
    name: str
    triggered: bool
    direction: Literal["BULL", "BEAR", "NEUTRAL", "SKIP"]
    raw_weight: float
    adj_weight: float = 0.0
    detail: str
    timed_out: bool = False
    data_source: str


class ConfluenceOutput(BaseModel):
    signals: list[AddonSignal]
    base_score: float = 40.0
    gross_score: float
    conflict_penalty: float = 0.0
    net_confidence: Annotated[float, Field(ge=0, le=92)] = 0.0
    has_conflict: bool = False
    position_advice: Literal["SKIP", "QUARTER", "HALF", "FULL"] = "SKIP"

    @model_validator(mode="after")
    def apply_conflict_and_position(self) -> "ConfluenceOutput":
        bull = [s for s in self.signals if s.direction == "BULL" and s.triggered]
        bear = [s for s in self.signals if s.direction == "BEAR" and s.triggered]
        if bull and bear:
            self.has_conflict = True
            self.conflict_penalty = min(len(bull), len(bear)) * 5.0
        self.net_confidence = max(
            0.0, min(92.0, self.gross_score - self.conflict_penalty)
        )
        c = self.net_confidence
        if c < 55:
            self.position_advice = "SKIP"
        elif c < 65:
            self.position_advice = "QUARTER"
        elif c < 78:
            self.position_advice = "HALF"
        else:
            self.position_advice = "FULL"
        return self


class EVRiskOutput(BaseModel):
    candidate: CandidateStrike
    entry_mid: float
    stop_loss: float
    target_1: float = 0.0
    target_2: float = 0.0
    target_3: float = 0.0
    avg_profit: float = 0.0
    ev: float = 0.0
    rr: float = 0.0
    ev_verdict: EVVerdict = EVVerdict.SKIP
    max_qty_lots: int = 0
    theta_exit_mode: Literal["scalp", "full_ladder"] = "full_ladder"

    @model_validator(mode="after")
    def compute_ev(self) -> "EVRiskOutput":
        self.target_1 = self.entry_mid * 1.30
        self.target_2 = self.entry_mid * 1.60
        self.target_3 = self.entry_mid * 2.00
        self.avg_profit = (
            (self.target_1 - self.entry_mid) * 0.5
            + (self.target_2 - self.entry_mid) * 0.3
            + (self.target_3 - self.entry_mid) * 0.2
        )
        pop = self.candidate.pop
        self.ev = (pop * self.avg_profit) - ((1 - pop) * self.entry_mid)
        self.rr = (self.target_1 - self.entry_mid) / max(
            self.entry_mid - self.stop_loss, 0.01
        )
        if self.ev > 20 and pop > 0.40:
            self.ev_verdict = EVVerdict.STRONG_BUY
        elif self.ev > 0 and pop > 0.30:
            self.ev_verdict = EVVerdict.BUY
        elif self.ev > 0:
            self.ev_verdict = EVVerdict.MARGINAL
        else:
            self.ev_verdict = EVVerdict.SKIP
        self.theta_exit_mode = (
            "scalp" if self.candidate.theta_survival_d < 0.5 else "full_ladder"
        )
        return self


class FinalRecommendation(BaseModel):
    spot: float
    trend: TrendBias
    regime: MarketRegime
    vix: float
    pcr: float
    em_1sigma: float
    expected_range: str
    trade_type: Literal["CE_BUY", "PE_BUY", "BOTH", "NONE"]
    ce: Optional[EVRiskOutput] = None
    pe: Optional[EVRiskOutput] = None
    combined_strategy: str
    best_trade_ev: float
    best_trade_pop: float
    best_breakeven: float
    theta_risk: str
    iv_crush_risk: str
    entry_price: float
    stop_loss: float
    target_1: float
    target_2: float
    target_3: float
    lot_size: int
    max_lots: int
    exit_mode: Literal["scalp", "full_ladder"]
    valid_until_ist: datetime
    overall_confidence: Annotated[float, Field(ge=0, le=92)]
    active_addons: list[str]
    warnings: list[str]
    skip_reason: Optional[str] = None
    trace_id: str
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=ZoneInfo("Asia/Kolkata"))
    )
    disclaimer: str = (
        "Probabilistic EV-based forecast. Not financial advice. "
        "Consult SEBI-registered advisor before trading."
    )


class ToolCallResult(BaseModel):
    name: str
    success: bool
    error: Optional[str] = None
    meta: dict = Field(default_factory=dict)


class MarketSessionStatus(BaseModel):
    is_open: bool
    reason: Optional[str] = None


class NSEIndiaVIX(BaseModel):
    value: float
    fetched_at: datetime


class FyersHistoricalResponse(BaseModel):
    symbol: str
    ohlcv: dict


class OIAnalysisOutput(BaseModel):
    support_levels: list[int] = Field(default_factory=list)
    resistance_levels: list[int] = Field(default_factory=list)
    comment: str = ""


class NiftyStateV3(BaseModel):
    session: Optional[MarketSessionStatus] = None
    chain: Optional[DhanOptionChainResponse] = None
    vix: Optional[NSEIndiaVIX] = None
    fii: Optional[NSEFIIData] = None
    hist: Optional[FyersHistoricalResponse] = None
    spec: Optional[NSEContractSpec] = None
    rfr: Optional[RiskFreeRate] = None
    events: list[ExtractedMarketEvent] = Field(default_factory=list)
    tte: Optional[TimeToExpiry] = None
    em: Optional[ExpectedMoveOutput] = None
    trend: Optional[TrendBias] = None
    regime: Optional[MarketRegime] = None
    oi: Optional[OIAnalysisOutput] = None
    candidates: list[CandidateStrike] = Field(default_factory=list)
    confluence: Optional[ConfluenceOutput] = None
    ce_ev: Optional[EVRiskOutput] = None
    pe_ev: Optional[EVRiskOutput] = None
    recommendation: Optional[FinalRecommendation] = None
    skip_reason: Optional[str] = None
    tool_log: list[ToolCallResult] = Field(default_factory=list)
    backtest_dt: Optional[datetime] = None

