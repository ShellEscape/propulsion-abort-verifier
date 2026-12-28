import unittest

from src_propulsion_verifier.models import Phase, RedLineConfig, TelemetryFrame, VerifierContext
from src_propulsion_verifier.sequencer import evaluate_tick


def _frame(
     tick: int,
     psi: float,
     *, 
     cmd_open: bool = True, 
     pos_pct: float = 100.0, 
     age_ms: int = 0, 
     pitch_deg: float = 0.0,
     yaw_deg: float = 0.0,) -> TelemetryFrame:
     ts = tick * 50
     return TelemetryFrame(
        tick=tick,
        timestamp_ms=ts,
        chamber_pressure_psi=psi,
        lox_valve_cmd_open=cmd_open,
        lox_valve_pos_pct=pos_pct,
        last_sensor_update_ms=ts - age_ms,
        tvc_pitch_deg=pitch_deg,
        tvc_yaw_deg=yaw_deg,
    )


class TestRedlineTriggers(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = RedLineConfig()

    def test_exact_limit_does_not_abort(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        for tick in (1, 2, 3):
            evaluate_tick(_frame(tick, 450.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.MAINSTAGE)
        self.assertEqual(ctx.latched_reasons, [])

    def test_overpressure_requires_debounce(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        evaluate_tick(_frame(1, 451.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.MAINSTAGE)

        evaluate_tick(_frame(2, 452.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-001:CHAMBER_OVERPRESSURE", ctx.latched_reasons)

    def test_single_spike_resets_counter(self) -> None:
        ctx = VerifierContext(phase=Phase.IGNITION)
        evaluate_tick(_frame(1, 460.0), ctx, self.cfg)
        evaluate_tick(_frame(2, 440.0), ctx, self.cfg)
        evaluate_tick(_frame(3, 460.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.IGNITION)

    def test_nan_pressure_faults(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        evaluate_tick(_frame(1, float("nan")), ctx, self.cfg)
        evaluate_tick(_frame(2, float("nan")), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-001:CHAMBER_OVERPRESSURE", ctx.latched_reasons)

    def test_stuck_open_valve_aborts(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        evaluate_tick(_frame(1, 300.0, cmd_open=False, pos_pct=25.0), ctx, self.cfg)
        evaluate_tick(_frame(2, 300.0, cmd_open=False, pos_pct=25.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("VALVE_STUCK_OPEN", ctx.latched_reasons)
    def test_gimbal_at_limit_does_not_abort(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        evaluate_tick(_frame(1, 300.0, pitch_deg=10.0, yaw_deg=-10.0), ctx, self.cfg)
        evaluate_tick(_frame(2, 300.0, pitch_deg=-10.0, yaw_deg=10.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.MAINSTAGE)

    def test_gimbal_limit_aborts_after_debounce(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        evaluate_tick(_frame(1, 300.0, pitch_deg=11.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.MAINSTAGE)

        evaluate_tick(_frame(2, 300.0, pitch_deg=11.5), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-004:TVC_GIMBAL_LIMIT", ctx.latched_reasons)

    def test_gimbal_negative_yaw_aborts(self) -> None:
        ctx = VerifierContext(phase=Phase.IGNITION)
        evaluate_tick(_frame(1, 300.0, yaw_deg=-12.0), ctx, self.cfg)
        evaluate_tick(_frame(2, 300.0, yaw_deg=-12.0), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-004:TVC_GIMBAL_LIMIT", ctx.latched_reasons)

    def test_nan_gimbal_faults(self) -> None:
        ctx = VerifierContext(phase=Phase.MAINSTAGE)
        evaluate_tick(_frame(1, 300.0, pitch_deg=float("nan")), ctx, self.cfg)
        evaluate_tick(_frame(2, 300.0, pitch_deg=float("nan")), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-004:TVC_GIMBAL_LIMIT", ctx.latched_reasons)

if __name__ == "__main__":
    unittest.main()
