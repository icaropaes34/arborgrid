import unittest

import pandas as pd

from src.risk import (
    STATUS_CRITICAL,
    STATUS_PREVENTIVE,
    STATUS_STABLE,
    apply_risk,
    classify_risk,
    explain_risk,
    threatened_solar_kw,
)


class RiskTests(unittest.TestCase):
    def test_risk_boundaries_are_strict(self):
        self.assertEqual(classify_risk(50.0, 1.0), STATUS_PREVENTIVE)
        self.assertEqual(classify_risk(50.1, 1.999), STATUS_CRITICAL)
        self.assertEqual(classify_risk(50.0, 4.999), STATUS_STABLE)
        self.assertEqual(classify_risk(50.1, 2.0), STATUS_PREVENTIVE)
        self.assertEqual(classify_risk(120.0, 4.999), STATUS_PREVENTIVE)
        self.assertEqual(classify_risk(120.0, 5.0), STATUS_STABLE)

    def test_preventive_storm_clearance_is_configurable(self):
        self.assertEqual(classify_risk(80.0, 6.0, 7.0), STATUS_PREVENTIVE)
        self.assertEqual(classify_risk(80.0, 6.0, 5.0), STATUS_STABLE)
        with self.assertRaisesRegex(ValueError, "não pode ser menor"):
            classify_risk(80.0, 1.0, 1.5)

    def test_explanation_identifies_storm_projection_band(self):
        reason = explain_risk(80.0, 4.2, 5.0)
        self.assertIn("faixa de projeção da copa", reason)

    def test_solar_sum_only_includes_critical_assets(self):
        source = pd.DataFrame(
            {
                "Ativo": ["A", "B", "C"],
                "Distância LiDAR (m)": [0.8, 1.9, 3.0],
                "Energia Solar (kW)": [150.0, 45.0, 500.0],
            }
        )
        scored = apply_risk(source, 80.0)
        self.assertEqual(threatened_solar_kw(scored), 195.0)
        self.assertEqual(
            scored.loc[scored["Ativo"] == "C", "Status"].item(),
            STATUS_PREVENTIVE,
        )


if __name__ == "__main__":
    unittest.main()
