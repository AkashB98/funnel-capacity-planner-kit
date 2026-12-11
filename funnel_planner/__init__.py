"""Funnel Capacity Planner Kit — day-by-day queue simulation of a
4-stage operations funnel (acquisition -> onboarding -> screening ->
activation) with binding-stage detection and a staffing solver."""

from .model import FunnelConfig, Stage, VolumeProfile, default_config, simulate
from .solver import binding_stage, solve_staffing
from .scenarios import run_scenarios

__all__ = [
    "FunnelConfig",
    "Stage",
    "VolumeProfile",
    "default_config",
    "simulate",
    "binding_stage",
    "solve_staffing",
    "run_scenarios",
]
__version__ = "0.1.0"
