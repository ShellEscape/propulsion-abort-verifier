from .models import Phase, RedLineConfig, TelemetryFrame, VerifierContext

NOMINAL_TRANSITIONS: dict[Phase, Phase] = {
    Phase.IDLE: Phase.PURGE,
    Phase.PURGE: Phase.CHILL_IN,
    Phase.CHILL_IN: Phase.IGNITION,
    Phase.IGNITION: Phase.MAINSTAGE,
    Phase.MAINSTAGE: Phase.SHUTDOWN,
    Phase.SHUTDOWN: Phase.IDLE,
}


def evaluate_tick(frame: TelemetryFrame, ctx: VerifierContext, cfg: RedLineConfig) -> VerifierContext:
    reasons: list[str] = []

    # 1. Staleness check (REQ-RED-002)
    age_ms = frame.timestamp_ms - frame.last_sensor_update_ms
    if age_ms > cfg.max_telemetry_age_ms:
        ctx.stale_violations += 1
    else:
        ctx.stale_violations = 0

    if ctx.stale_violations >= cfg.stale_debounce_ticks and ctx.phase not in (Phase.IDLE, Phase.SAFING):
        reasons.append("REQ-RED-002:STALE_TELEMETRY")

    # 2. Over-pressure check during active firing phases (REQ-RED-001)
    if ctx.phase in (Phase.IGNITION, Phase.MAINSTAGE):
        if frame.chamber_pressure_psi > cfg.max_chamber_psi:
            ctx.pressure_violations += 1
        else:
            ctx.pressure_violations = 0

        if ctx.pressure_violations >= cfg.pressure_debounce_ticks:
            reasons.append("REQ-RED-001:CHAMBER_OVERPRESSURE")

    # 3. Stuck-open valve check
    if not frame.lox_valve_cmd_open and frame.lox_valve_pos_pct > cfg.valve_stuck_tolerance_pct:
        ctx.valve_stuck_ticks += 1
    else:
        ctx.valve_stuck_ticks = 0

    if ctx.valve_stuck_ticks >= cfg.valve_stuck_ticks and ctx.phase != Phase.IDLE:
        reasons.append("VALVE_STUCK_OPEN")

    # 4. State transitions & latch persistence (REQ-RED-003)
    if reasons:
        ctx.phase = Phase.ABORT_LATCHED
        ctx.clear_ticks = 0
        for r in reasons:
            if r not in ctx.latched_reasons:
                ctx.latched_reasons.append(r)
    elif ctx.phase == Phase.ABORT_LATCHED:
        if frame.chamber_pressure_psi < 20.0 and not frame.lox_valve_cmd_open:
            ctx.clear_ticks += 1
        else:
            ctx.clear_ticks = 0

        if ctx.clear_ticks >= cfg.clear_ticks_for_safing:
            ctx.phase = Phase.SAFING

    ctx.trace.append({
        "tick": frame.tick,
        "phase": ctx.phase.value,
        "psi": frame.chamber_pressure_psi,
        "age_ms": age_ms,
        "reasons": reasons,
        "latched": list(ctx.latched_reasons),
    })
    return ctx