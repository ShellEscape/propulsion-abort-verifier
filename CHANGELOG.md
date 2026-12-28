# Changelog

All notable changes to `propulsion-abort-verifier` are documented here.

## [0.2.0] - TVC Gimbal Angle Limit (`REQ-RED-004`)

### Added
- **`requirements/redlines.yaml`**: Added `REQ-RED-004` (`max_gimbal_deg: 10.0`, `debounce_ticks: 2`, `active_phase: [IGNITION, MAINSTAGE]`) watching `tvc_pitch_deg` and `tvc_yaw_deg`.
- **`src_propulsion_verifier/models.py`**:
  - Added `tvc_pitch_deg: float = 0.0` and `tvc_yaw_deg: float = 0.0` to `TelemetryFrame`.
  - Added `max_gimbal_deg: float = 10.0`, `gimbal_debounce_ticks: int = 2`, and `gimbal_active_phases` to `RedLineConfig`.
  - Added `gimbal_violations: int = 0` to `VerifierContext`.
- **`src_propulsion_verifier/config_loader.py`**: Loaded `REQ-RED-004` (`max_gimbal_deg`, `debounce_ticks`, `active_phase`) into `RedLineConfig`.
- **`src_propulsion_verifier/sequencer.py`**:
  - Added TVC gimbal angle check (`abs(pitch) > max` or `abs(yaw) > max`, plus `math.isfinite` check for `NaN`/`inf`) with debounce latching `REQ-RED-004:TVC_GIMBAL_LIMIT`.
  - Added `ctx.gimbal_violations == 0` guard to nominal phase `advance`.
- **`tests/test_redline_triggers.py`**: Added 4 TVC tests (exact `±10.0°` limit passes, positive pitch abort after debounce, negative yaw abort, and `NaN` gimbal fault).

---

## [0.1.0] - Initial Fixes, Nominal Transitions & Tests

### Baseline (what was already there)
- Core package layout under `src_propulsion_verifier/` (`models.py`, `config_loader.py`, `sequencer.py`, `harness.py`).
- YAML redlines for chamber over-pressure (`REQ-RED-001`), telemetry staleness (`REQ-RED-002`), and abort latch safing (`REQ-RED-003`).
- Harness generating `artifacts/trace_run.json` and `artifacts/manifest.json` with SHA-256 hashes.
- Empty placeholders: `pyproject.toml`, `README.md`, `redline.py`, `traceability.py`, and all 4 files under `tests/`.

### Fixed
- **`harness.py`**: Fixed `load_redline_config` import (`.models` → `.config_loader`), wrapped `yaml_path`/`out_dir` in `Path(...)`, removed in-place mutation of `frame.lox_valve_cmd_open`, and added a runnable `__main__` sample scenario.
- **`models.py`**: Removed stray `load_redline_config()` stub, added missing `valve_stuck_tolerance_pct`, `valve_stuck_ticks`, `safe_pressure_psi`, `pressure_active_phases`, and `stale_active_phases`, and aligned `stale_debounce_ticks` default with YAML.
- **`config_loader.py`**: Fixed `active_phases` → `active_phase` key mismatch so YAML phase validation runs, and passed validated phase sets into `RedLineConfig`.
- **`sequencer.py`**:
  - Enforced valve-open blocking locally inside `evaluate_tick` during `ABORT_LATCHED`/`SAFING`.
  - Used `RedLineConfig` phase sets and `safe_pressure_psi` instead of hardcoded values.
  - Added `math.isfinite` checks for pressure/valve position and treated negative `age_ms` as stale.
  - Required fresh telemetry, finite pressure `< safe_pressure_psi`, and closed valve position before incrementing `clear_ticks`.
- **`.gitignore`**: Fixed `.artifacts/` → `artifacts/` and removed duplicate `__pycache__` entry.

### Added
- **`sequencer.py`**: Added `NOMINAL_TRANSITIONS` (`IDLE → PURGE → CHILL_IN → IGNITION → MAINSTAGE → SHUTDOWN → IDLE`) and optional `advance: bool = False` parameter (guarded against active violations).
- **`pyproject.toml`**: Added minimal packaging metadata declaring `PyYAML>=6.0`.
- **`tests/`**: Added 15 stdlib `unittest` tests across `test_redline_triggers.py`, `test_latch_and_recovery.py`, `test_race_and_stale_data.py`, and `test_nominal_sequence.py`.
