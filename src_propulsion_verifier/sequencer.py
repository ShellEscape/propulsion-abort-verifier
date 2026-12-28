import math
from .models import Phase, RedLineConfig, TelemetryFrame, VerifierContext

NOMINAL_TRANSITIONS: dict[Phase, Phase] = {
    Phase.IDLE: Phase.PURGE,
    Phase.PURGE: Phase.CHILL_IN,
    Phase.CHILL_IN: Phase.IGNITION,
    Phase.IGNITION: Phase.MAINSTAGE,
    Phase.MAINSTAGE: Phase.SHUTDOWN,
    Phase.SHUTDOWN: Phase.IDLE,
}


def evaluate_tick(
    frame: TelemetryFrame,
    ctx: VerifierContext,
    cfg: RedLineConfig,
    *,
    advance: bool = False,
) -> VerifierContext:
    reasons: list[str] = []

    # Block valve-open commands once latched or safing (without mutating frame)
    cmd_open = False if ctx.phase in (Phase.ABORT_LATCHED, Phase.SAFING) else frame.lox_valve_cmd_open

    # 1. Staleness / clock-skew check (REQ-RED-002)
    age_ms = frame.timestamp_ms - frame.last_sensor_update_ms
    telemetry_fresh = 0 <= age_ms <= cfg.max_telemetry_age_ms
    if not telemetry_fresh:
        ctx.stale_violations += 1
    else:
        ctx.stale_violations = 0

    if ctx.stale_violations >= cfg.stale_debounce_ticks and ctx.phase in cfg.stale_active_phases:
        reasons.append("REQ-RED-002:STALE_TELEMETRY")

    # 2. Over-pressure / non-finite check during active firing phases (REQ-RED-001)
    pressure_finite = math.isfinite(frame.chamber_pressure_psi)
    if ctx.phase in cfg.pressure_active_phases:
        if not pressure_finite or frame.chamber_pressure_psi > cfg.max_chamber_psi:
            ctx.pressure_violations += 1
        else:
            ctx.pressure_violations = 0

        if ctx.pressure_violations >= cfg.pressure_debounce_ticks:
            reasons.append("REQ-RED-001:CHAMBER_OVERPRESSURE")


    # 3. TVC gimbal angle check (REQ-RED-004)
    gimbal_finite = math.isfinite(frame.tvc_pitch_deg) and math.isfinite(frame.tvc_yaw_deg)
    if ctx.phase in cfg.gimbal_active_phases:
        if(
            not gimbal_finite
            or abs(frame.tvc_pitch_deg) > cfg.max_gimbal_deg
            or abs(frame.tvc_yaw_deg) > cfg.max_gimbal_deg
        ):
            ctx.gimbal_violations += 1
        else:
            ctx.gimbal_violations = 0

        if ctx.gimbal_violations >= cfg.gimbal_debounce_ticks:
            reasons.append("REQ-RED-004:TVC_GIMBAL_LIMIT")


    # 4. Stuck-open / non-finite valve position check
    valve_pos_finite = math.isfinite(frame.lox_valve_pos_pct)
    valve_open_fault = (not cmd_open) and (
        not valve_pos_finite or frame.lox_valve_pos_pct > cfg.valve_stuck_tolerance_pct
    )
    if valve_open_fault:
        ctx.valve_stuck_ticks += 1
    else:
        ctx.valve_stuck_ticks = 0

    if ctx.valve_stuck_ticks >= cfg.valve_stuck_ticks and ctx.phase != Phase.IDLE:
        reasons.append("VALVE_STUCK_OPEN")

    # 5. State transitions & latch persistence (REQ-RED-003)
    if reasons:
        ctx.phase = Phase.ABORT_LATCHED
        ctx.clear_ticks = 0
        for r in reasons:
            if r not in ctx.latched_reasons:
                ctx.latched_reasons.append(r)
    elif ctx.phase == Phase.ABORT_LATCHED:
        safe_reading = (
            telemetry_fresh
            and pressure_finite
            and frame.chamber_pressure_psi < cfg.safe_pressure_psi
            and not cmd_open
            and valve_pos_finite
            and frame.lox_valve_pos_pct <= cfg.valve_stuck_tolerance_pct
        )
        if safe_reading:
            ctx.clear_ticks += 1
        else:
            ctx.clear_ticks = 0

        if ctx.clear_ticks >= cfg.clear_ticks_for_safing:
            ctx.phase = Phase.SAFING
    elif (
        advance
        and ctx.phase in NOMINAL_TRANSITIONS
        and ctx.stale_violations == 0
        and ctx.pressure_violations == 0
        and ctx.valve_stuck_ticks == 0
        and ctx.gimbal_violations == 0
    ):
        ctx.phase = NOMINAL_TRANSITIONS[ctx.phase]

    ctx.trace.append({
        "tick": frame.tick,
        "phase": ctx.phase.value,
        "psi": frame.chamber_pressure_psi,
        "age_ms": age_ms,
        "reasons": reasons,
        "latched": list(ctx.latched_reasons),
    })
    return ctx