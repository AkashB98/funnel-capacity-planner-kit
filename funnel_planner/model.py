"""Core day-by-day queue simulation for a 4-stage operations funnel.

Stages (fixed order, no retention stage):
    acquisition -> onboarding -> screening -> activation

Design choices, stated plainly:
- Stage conversion rates are FIXED INPUTS. They are never computed
  from event data.
- Incoming volume is a flat or step profile. There is no forecasting
  model and no backtest anywhere in this kit.
- A stage's daily capacity is headcount * per-person daily throughput.
- Work flows downstream on the same day it is processed: the output of
  stage i becomes available input to stage i+1 later that same day.
  Whatever a stage cannot process stays in its backlog for tomorrow.
"""
from __future__ import annotations

from dataclasses import dataclass, field

STAGE_ORDER = ("acquisition", "onboarding", "screening", "activation")


@dataclass(frozen=True)
class Stage:
    name: str
    headcount: int
    throughput_per_person: float  # items one person clears per day
    conversion_to_next: float  # fixed input, 0..1; 1.0 for activation

    @property
    def capacity(self) -> float:
        return self.headcount * self.throughput_per_person

    def validate(self) -> None:
        if self.headcount < 0:
            raise ValueError(f"{self.name}: headcount must be >= 0")
        if self.throughput_per_person <= 0:
            raise ValueError(f"{self.name}: throughput_per_person must be > 0")
        if not 0.0 <= self.conversion_to_next <= 1.0:
            raise ValueError(f"{self.name}: conversion_to_next must be in [0, 1]")


@dataclass(frozen=True)
class VolumeProfile:
    """Flat or step incoming volume (items/day entering acquisition)."""

    kind: str  # "flat" or "step"
    base: float
    step_day: int = 0  # 1-indexed day the step takes effect (step only)
    step_value: float = 0.0

    def volume_on(self, day: int) -> float:  # day is 1-indexed
        if self.kind == "flat":
            return float(self.base)
        if self.kind == "step":
            return float(self.step_value) if day >= self.step_day else float(self.base)
        raise ValueError(f"unknown volume profile kind: {self.kind!r}")

    def average_daily(self, days: int) -> float:
        return sum(self.volume_on(d) for d in range(1, days + 1)) / days

    def validate(self) -> None:
        if self.base < 0:
            raise ValueError("volume base must be >= 0")
        if self.kind not in ("flat", "step"):
            raise ValueError("volume kind must be 'flat' or 'step'")


@dataclass(frozen=True)
class FunnelConfig:
    stages: tuple[Stage, ...]
    volume: VolumeProfile
    days: int

    def validate(self) -> None:
        names = tuple(s.name for s in self.stages)
        if names != STAGE_ORDER:
            raise ValueError(f"stages must be exactly {STAGE_ORDER}, got {names}")
        if self.days < 1:
            raise ValueError("days must be >= 1")
        for s in self.stages:
            s.validate()
        if self.stages[-1].conversion_to_next != 1.0:
            raise ValueError("activation conversion_to_next must be 1.0")
        self.volume.validate()

    def stage(self, name: str) -> Stage:
        for s in self.stages:
            if s.name == name:
                return s
        raise KeyError(name)

    def with_stage(self, name: str, **changes) -> "FunnelConfig":
        from dataclasses import replace

        stages = tuple(
            replace(s, **changes) if s.name == name else s for s in self.stages
        )
        return FunnelConfig(stages=stages, volume=self.volume, days=self.days)

    def with_volume(self, volume: VolumeProfile) -> "FunnelConfig":
        return FunnelConfig(stages=self.stages, volume=volume, days=self.days)


@dataclass
class StageDay:
    stage: str
    day: int
    input: float
    backlog_start: float
    processed: float
    output: float
    backlog_end: float
    utilization: float  # processed / capacity (0 if capacity is 0)


@dataclass
class SimulationResult:
    config: FunnelConfig
    days: list[list[StageDay]] = field(default_factory=list)

    @property
    def total_activated(self) -> float:
        return round(sum(d[-1].processed for d in self.days), 6)

    @property
    def total_entered(self) -> float:
        return round(
            sum(self.config.volume.volume_on(i + 1) for i in range(len(self.days))), 6
        )

    def final_backlog(self) -> dict[str, float]:
        if not self.days:
            return {name: 0.0 for name in STAGE_ORDER}
        return {sd.stage: round(sd.backlog_end, 6) for sd in self.days[-1]}

    def total_backlog(self) -> float:
        return round(sum(self.final_backlog().values()), 6)

    def stage_totals(self) -> dict[str, dict[str, float]]:
        out: dict[str, dict[str, float]] = {}
        for idx, name in enumerate(STAGE_ORDER):
            out[name] = {
                "processed": round(sum(d[idx].processed for d in self.days), 6),
                "output": round(sum(d[idx].output for d in self.days), 6),
                "final_backlog": round(self.days[-1][idx].backlog_end, 6)
                if self.days
                else 0.0,
            }
        return out


def simulate(config: FunnelConfig) -> SimulationResult:
    config.validate()
    backlog = {name: 0.0 for name in STAGE_ORDER}
    result = SimulationResult(config=config)
    for day in range(1, config.days + 1):
        incoming = float(config.volume.volume_on(day))
        day_rows: list[StageDay] = []
        for stage in config.stages:
            available = backlog[stage.name] + incoming
            processed = min(available, stage.capacity)
            output = processed * stage.conversion_to_next
            backlog_end = available - processed
            util = (processed / stage.capacity) if stage.capacity > 0 else 0.0
            day_rows.append(
                StageDay(
                    stage=stage.name,
                    day=day,
                    input=round(incoming, 6),
                    backlog_start=round(backlog[stage.name], 6),
                    processed=round(processed, 6),
                    output=round(output, 6),
                    backlog_end=round(backlog_end, 6),
                    utilization=round(util, 6),
                )
            )
            backlog[stage.name] = backlog_end
            incoming = output  # downstream input, same day
        result.days.append(day_rows)
    return result


def default_config() -> FunnelConfig:
    """Deterministic synthetic demo config. No real or personal data."""
    return FunnelConfig(
        stages=(
            Stage("acquisition", headcount=8, throughput_per_person=30.0, conversion_to_next=0.60),
            Stage("onboarding", headcount=8, throughput_per_person=20.0, conversion_to_next=0.50),
            Stage("screening", headcount=4, throughput_per_person=12.0, conversion_to_next=0.80),
            Stage("activation", headcount=4, throughput_per_person=25.0, conversion_to_next=1.0),
        ),
        volume=VolumeProfile(kind="flat", base=200.0),
        days=20,
    )
