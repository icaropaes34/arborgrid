import unittest

import pandas as pd

from src.simulation import build_simulated_pilot, stable_sample_points


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.reference = pd.DataFrame(
            {
                "Ativo": [str(number) for number in range(1_000, 1_100)],
                "Latitude": [-25.5 + number / 100_000 for number in range(100)],
                "Longitude": [-54.6 + number / 100_000 for number in range(100)],
                "Município": ["Foz do Iguaçu"] * 100,
                "Código Município": ["4108304"] * 100,
                "Origem Coordenada": ["REAL"] * 100,
            }
        )

    def test_stable_sample_is_repeatable(self):
        first = stable_sample_points(self.reference, 20)
        second = stable_sample_points(self.reference.sample(frac=1, random_state=7), 20)
        self.assertEqual(first["Ativo"].tolist(), second["Ativo"].tolist())

    def test_pilot_uses_real_coordinates_and_simulated_fields(self):
        pilot = build_simulated_pilot(self.reference, sample_size=50)
        self.assertEqual(len(pilot), 50)
        self.assertTrue(set(pilot["Ativo"]).issubset(set(self.reference["Ativo"])))
        self.assertTrue(pilot["Distância LiDAR (m)"].between(0.4, 10.2).all())
        self.assertIn("SIMULADO", pilot["Origem do Risco"].iloc[0])
        self.assertIn("Coordenada real", pilot["Fonte dos Dados"].iloc[0])


if __name__ == "__main__":
    unittest.main()

