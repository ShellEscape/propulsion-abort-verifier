import unittest

from src_propulsion_verifier.models import Phase, RedLineConfig, TelemetryFrame, VerifierContext
from src_propulsion_verifier.sequencer import evaluate_tick


def _frame(
    tick: int,
    psi: float = 300.0,
    *,
    cmd_open: bool = True,
    pos_pct: float = 100.0,
    age_ms: int = 0,
) -> TelemetryFrame:
    ts = tick * 50
    return TelemetryFrame(
        tick=tick,
        timestamp_ms=ts,
        chamber_pressure_psi=psi,
        lox_valve_cmd_open=cmd_open,
        lox_valve_pos_pct=pos_pct,
        last_sensor_update_ms=ts - age_ms,
    )


class TestNominalSequence(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = RedLineConfig()

    def test_full_nominal_cycle(self) -> None:
        expected = [
            Phase.PURGE,
            Phase.CHILL_IN,
            Phase.IGNITION,
            Phase.MAINSTAGE,
            Phase.SHUTDOWN,
            Phase.IDLE,
        ]
        ctx = VerifierContext(phase=Phase.IDLE)
        for tick, expected_phase in enumerate(expected, start=1):
            evaluate_tick(_frame(tick), ctx, self.cfg, advance=True)
            self.assertEqual(ctx.phase, expected_phase)

    def test_does_not_advance_by_default(self) -> None:
        ctx = VerifierContext(phase=Phase.IDLE)
        evaluate_tick(_frame(1), ctx, self.cfg)
        self.assertEqual(ctx.phase, Phase.IDLE)

    def test_abort_and_safing_cannot_advance(self) -> None:
        for locked_phase in (Phase.ABORT_LATCHED, Phase.SAFING):
            ctx = VerifierContext(phase=locked_phase)
            evaluate_tick(_frame(1, psi=300.0, cmd_open=False, pos_pct=0.0), ctx, self.cfg, advance=True)
            self.assertEqual(ctx.phase, locked_phase)

    def test_active_violation_blocks_advance(self) -> None:
        ctx = VerifierContext(phase=Phase.IGNITION)
        evaluate_tick(_frame(1, psi=460.0), ctx, self.cfg, advance=True)
        self.assertEqual(ctx.phase, Phase.IGNITION)
        self.assertEqual(ctx.pressure_violations, 1)


if __name__ == "__main__":
    unittest.main()
