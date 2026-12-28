import unittest

from src_propulsion_verifier.models import Phase, RedLineConfig, TelemetryFrame, VerifierContext
from src_propulsion_verifier.sequencer import evaluate_tick


def _frame(tick: int, age_ms: int, psi: float = 300.0) -> TelemetryFrame:
    ts = tick * 50
    return TelemetryFrame(
        tick=tick,
        timestamp_ms=ts,
        chamber_pressure_psi=psi,
        lox_valve_cmd_open=True,
        lox_valve_pos_pct=100.0,
        last_sensor_update_ms=ts - age_ms,
    )


class TestStaleData(unittest.TestCase):
    def test_stale_telemetry_aborts_after_three_ticks(self) -> None:
        cfg = RedLineConfig()
        ctx = VerifierContext(phase=Phase.PURGE)

        evaluate_tick(_frame(1, 200), ctx, cfg)
        evaluate_tick(_frame(2, 200), ctx, cfg)
        self.assertEqual(ctx.phase, Phase.PURGE)

        evaluate_tick(_frame(3, 200), ctx, cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-002:STALE_TELEMETRY", ctx.latched_reasons)

    def test_negative_age_treated_as_stale(self) -> None:
        cfg = RedLineConfig()
        ctx = VerifierContext(phase=Phase.MAINSTAGE)

        for tick in (1, 2, 3):
            evaluate_tick(_frame(tick, -50), ctx, cfg)
        self.assertEqual(ctx.phase, Phase.ABORT_LATCHED)
        self.assertIn("REQ-RED-002:STALE_TELEMETRY", ctx.latched_reasons)

    def test_stale_telemetry_ignored_outside_active_phases(self) -> None:
        cfg = RedLineConfig()
        ctx = VerifierContext(phase=Phase.SHUTDOWN)

        for tick in (1, 2, 3):
            evaluate_tick(_frame(tick, 200), ctx, cfg)
        self.assertEqual(ctx.phase, Phase.SHUTDOWN)


if __name__ == "__main__":
    unittest.main()
