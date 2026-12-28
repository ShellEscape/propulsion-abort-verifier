import unittest

from src_propulsion_verifier.models import Phase, RedLineConfig, TelemetryFrame, VerifierContext
from src_propulsion_verifier.sequencer import evaluate_tick


def _frame(tick: int, psi: float, *, cmd_open: bool = False, pos_pct: float = 0.0, age_ms: int = 0) -> TelemetryFrame:
    ts = tick * 50
    return TelemetryFrame(
        tick=tick,
        timestamp_ms=ts,
        chamber_pressure_psi=psi,
        lox_valve_cmd_open=cmd_open,
        lox_valve_pos_pct=pos_pct,
        last_sensor_update_ms=ts - age_ms,
    )


class TestLatchAndRecovery(unittest.TestCase):
    def test_requires_five_clear_ticks_for_safing(self) -> None:
        cfg = RedLineConfig(clear_ticks_for_safing=5)
        ctx = VerifierContext(phase=Phase.ABORT_LATCHED, latched_reasons=["REQ-RED-001:CHAMBER_OVERPRESSURE"])

        for tick in range(1, 5):
            evaluate_tick(_frame(tick, 10.0), ctx, cfg)
            self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)

        evaluate_tick(_frame(5, 10.0), ctx, cfg)
        self.assertEqual(ctx.phase, Phase.SAFING)

    def test_open_cmd_blocked_without_mutating_frame(self) -> None:
        cfg = RedLineConfig(clear_ticks_for_safing=2)
        ctx = VerifierContext(phase=Phase.ABORT_LATCHED)
        frame = _frame(1, 10.0, cmd_open=True, pos_pct=0.0)

        evaluate_tick(frame, ctx, cfg)
        self.assertTrue(frame.lox_valve_cmd_open)
        self.assertEqual(ctx.clear_ticks, 1)

    def test_stale_reading_blocks_safing(self) -> None:
        cfg = RedLineConfig(clear_ticks_for_safing=2)
        ctx = VerifierContext(phase=Phase.ABORT_LATCHED)

        evaluate_tick(_frame(1, 10.0, age_ms=0), ctx, cfg)
        evaluate_tick(_frame(2, 10.0, age_ms=200), ctx, cfg)
        self.assertEqual(ctx.clear_ticks, 0)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)


if __name__ == "__main__":
    unittest.main()
