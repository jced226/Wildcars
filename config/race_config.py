from dataclasses import dataclass


@dataclass(frozen=True)
class RaceConfig:
    total_laps: int = 3
    pit_after_lap: int = 1  # Team strategy, allowed after lap 1 or 2.
    race_timeout: float = 180.0
    button_start_delay: float = 5.0
