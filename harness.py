# src_propulsion_verifier/harness.py
import hashlib
import json
from pathlib import Path
from .models import load_redline_config
from .models import Phase, TelemetryFrame, VerifierContext
from .sequencer import evaluate_tick

def run_scenario(
    yaml_path: Path,
    frames: list[TelemetryFrame],
    initial_phase: Phase = Phase.MAINSTAGE,
    out_dir: Path = Path("artifacts"),
) -> dict:
    cfg, reqs = load_redline_config()
    ctx = VerifierContext(phase=initial_phase)

    for frame in frames:
        # Block open commands once latched or safing
        if ctx.phase in (Phase.ABORT_LATCHED, Phase.SAFING):
            frame.lox_valve_cmd_open = False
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