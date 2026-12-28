# src_propulsion_verifier/config_loader.py
from pathlib import Path
import yaml
from .models import Phase, RedLineConfig

def load_redline_config(yaml_path: str | Path) -> tuple[RedLineConfig, dict[str, dict]]:
    data = yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8"))
    reqs = {item["id"]: item for item in data.get("requirements", [])}

    r1 = reqs["REQ-RED-001"]
    r2 = reqs["REQ-RED-002"]
    r3 = reqs["REQ-RED-003"]
    r4 = reqs["REQ-RED-004"]

    # Validate allowed phase names early
    valid_phases = {p.value for p in Phase}
    for req_id, item in reqs.items():
        for phase_name in item.get("active_phase", []):
            if phase_name not in valid_phases:
                raise ValueError(f"{req_id} references unknown phase: {phase_name}")

    pressure_phases = frozenset(Phase(name) for name in r1.get("active_phase", []))
    stale_phases = frozenset(Phase(name) for name in r2.get("active_phase", []))
    gimbal_phases = frozenset(Phase(name) for name in r4.get("active_phase",[]))


    cfg = RedLineConfig(
        max_chamber_psi=float(r1["max_psi"]),
        pressure_debounce_ticks=int(r1["debounce_ticks"]),
        max_telemetry_age_ms=int(r2["max_age_ms"]),
        stale_debounce_ticks=int(r2["debounce_ticks"]),
        clear_ticks_for_safing=int(r3["min_clear_ticks_for_safe"]),
        pressure_active_phases=pressure_phases,
        stale_active_phases=stale_phases,
        max_gimbal_deg=float(r4["max_gimbal_deg"]),
        gimbal_debounce_ticks=int(r4["debounce_ticks"]),
        gimbal_active_phases=gimbal_phases,
    )
    return cfg, reqs