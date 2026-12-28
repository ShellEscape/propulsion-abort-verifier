from dataclasses import dataclass, field
from enum import Enum

class Phase(str, Enum):
    IDLE = "IDLE"
    PURGE = "PURGE"
    CHILL_IN = "CHILL_IN"
    IGNITION = "IGNITION"
    MAINSTAGE = "MAINSTAGE"
    SHUTDOWN = "SHUTDOWN"
    ABORT_LATCHED = "ABORT_LATCHED"
    SAFING = "SAFING"

@dataclass
class TelemetryFrame:
    tick: int
    timestamp_ms: int
    chamber_pressure_psi: float
    lox_valve_cmd_open: bool
    lox_valve_pos_pct: float
    last_sensor_update_ms: int
    tvc_pitch_deg: float = 0.0
    tvc_yaw_deg: float = 0.0


@dataclass
class RedLineConfig:
    max_chamber_psi: float = 450.0
    pressure_debounce_ticks: int = 2
    max_telemetry_age_ms: int = 150
    stale_debounce_ticks: int = 3
    valve_stuck_tolerance_pct: float = 5.0
    valve_stuck_ticks: int = 2
    safe_pressure_psi: float = 20.0
    clear_ticks_for_safing: int = 5
    max_gimbal_deg: float = 10.0
    gimbal_debounce_ticks: int = 2
    pressure_active_phases: frozenset[Phase] = frozenset({Phase.IGNITION, Phase.MAINSTAGE})
    gimbal_active_phases: frozenset[Phase] = frozenset({Phase.IGNITION, Phase.MAINSTAGE})
    stale_active_phases: frozenset[Phase] = frozenset({
        Phase.PURGE,
        Phase.CHILL_IN,
        Phase.IGNITION,
        Phase.MAINSTAGE,
    })

@dataclass
class VerifierContext:
    phase: Phase = Phase.IDLE
    pressure_violations: int = 0
    stale_violations: int = 0
    valve_stuck_ticks: int = 0
    gimbal_violations: int = 0
    clear_ticks: int = 0
    latched_reasons: list[str] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)