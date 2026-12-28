# src_propulsion_verifier/harness.py
import hashlib
import json
from pathlib import Path
from .config_loader import load_redline_config
from .models import Phase, TelemetryFrame, VerifierContext
from .sequencer import evaluate_tick

def run_scenario(
    yaml_path: str | Path,
    frames: list[TelemetryFrame],
    initial_phase: Phase = Phase.MAINSTAGE,
    out_dir: str | Path = Path("artifacts"),
) -> dict:
    yaml_path = Path(yaml_path)
    out_dir = Path(out_dir)

    cfg, reqs = load_redline_config(yaml_path)
    ctx = VerifierContext(phase=initial_phase)

    for frame in frames:
        evaluate_tick(frame, ctx, cfg)

    out_dir.mkdir(parents=True, exist_ok=True)
    trace_bytes = json.dumps(ctx.trace, indent=2).encode("utf-8")
    trace_path = out_dir / "trace_run.json"
    trace_path.write_bytes(trace_bytes)

    req_hash = hashlib.sha256(yaml_path.read_bytes()).hexdigest()
    trace_hash = hashlib.sha256(trace_bytes).hexdigest()

    manifest = {
        "requirements_file": str(yaml_path),
        "requirements_sha256": req_hash,
        "requirement_ids": sorted(reqs.keys()),
        "final_phase": ctx.phase.value,
        "latched_reasons": ctx.latched_reasons,
        "trace_file": str(trace_path),
        "trace_sha256": trace_hash,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    default_yaml = Path(__file__).resolve().parent.parent / "requirements" / "redlines.yaml"
    sample_frames = [
        TelemetryFrame(tick=1, timestamp_ms=100, chamber_pressure_psi=460.0, lox_valve_cmd_open=True, lox_valve_pos_pct=100.0, last_sensor_update_ms=100),
        TelemetryFrame(tick=2, timestamp_ms=150, chamber_pressure_psi=465.0, lox_valve_cmd_open=True, lox_valve_pos_pct=100.0, last_sensor_update_ms=150),
    ]
    result = run_scenario(default_yaml, sample_frames)
    print(json.dumps(result, indent=2))