import unittest
from pathlib import Path

from src.data import load_and_validate_support_points
from src.risk import (
    STATUS_CRITICAL,
    STATUS_PREVENTIVE,
    apply_risk,
    threatened_solar_kw,
)
from src.simulation import build_simulated_pilot


PROJECT_DIR = Path(__file__).resolve().parents[1]


class FozIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.points = load_and_validate_support_points(
            PROJECT_DIR / "data" / "pontos_suporte_foz.csv"
        )
        cls.pilot = build_simulated_pilot(cls.points, sample_size=500)

    def test_packaged_reference_has_expected_quality(self):
        self.assertEqual(len(self.points), 44_486)
        self.assertEqual(self.points["Ativo"].nunique(), 44_486)
        self.assertFalse(self.points[["Latitude", "Longitude"]].duplicated().any())
        self.assertTrue(self.points["Latitude"].between(-25.7, -25.2).all())
        self.assertTrue(self.points["Longitude"].between(-54.7, -54.3).all())

    def test_extreme_storm_scenario_is_reproducible(self):
        scored = apply_risk(self.pilot, 80.0)
        critical = int((scored["Status"] == STATUS_CRITICAL).sum())
        preventive = int((scored["Status"] == STATUS_PREVENTIVE).sum())
        self.assertEqual(critical, 115)
        self.assertEqual(preventive, 151)
        self.assertEqual(threatened_solar_kw(scored), 4_010.0)


if __name__ == "__main__":
    unittest.main()
