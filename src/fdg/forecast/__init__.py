"""Forecast and what-if scenarios (Feature 4)."""

from fdg.forecast.forecast import forecast_history
from fdg.forecast.io import HistoryFileError, load_history_csv
from fdg.forecast.models import Baseline, History, Scenario, ScenarioResult
from fdg.forecast.scenarios import run_scenario

__all__ = [
    "Baseline",
    "History",
    "HistoryFileError",
    "Scenario",
    "ScenarioResult",
    "forecast_history",
    "load_history_csv",
    "run_scenario",
]
