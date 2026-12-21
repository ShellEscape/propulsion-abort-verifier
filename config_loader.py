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

    # Validate allowed phase names early
    valid_phases = {p.value for p in Phase}
    for req_id, item in reqs.items():
        for phase_name in item.get("active_phases", [r1, r2, r3]):
            if phase_name not in valid_phases:
                raise ValueError(f"{req_id} references unknown phase: {phase_name}")

    cfg = RedLineConfig(
        max_chamber_psi=float(r1["max_psi"]),
        pressure_debounce_ticks=int(r1["debounce_ticks"]),
        max_telemetry_age_ms=int(r2["max_age_ms"]),
        stale_debounce_ticks=int(r2["debounce_ticks"]),
        clear_ticks_for_safing=int(r3["min_clear_ticks_for_safe"]),
    )
    return cfg, reqs