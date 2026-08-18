from io import BytesIO
import unittest

from src.data import DataValidationError, load_and_validate_assets


class DataTests(unittest.TestCase):
    def test_accepts_minimum_schema_and_fills_optional_fields(self):
        csv = (
            "Ativo,Latitude,Longitude,Espécie,Distância LiDAR (m),Energia Solar (kW)\n"
            "P-1,-25.51,-54.58,Ipê,1.2,20\n"
        ).encode("utf-8")
        result = load_and_validate_assets(BytesIO(csv))
        self.assertEqual(result.loc[0, "Município"], "Foz do Iguaçu")
        self.assertEqual(result.loc[0, "Alimentador"], "Não informado")

    def test_accepts_semicolon_and_decimal_comma(self):
        csv = (
            "Ativo;Latitude;Longitude;Espécie;Distância LiDAR (m);Energia Solar (kW)\n"
            "P-1;-25,51;-54,58;Ipê;1,2;20,5\n"
        ).encode("utf-8")
        result = load_and_validate_assets(BytesIO(csv))
        self.assertAlmostEqual(result.loc[0, "Distância LiDAR (m)"], 1.2)

    def test_rejects_negative_distance(self):
        csv = (
            "Ativo,Latitude,Longitude,Espécie,Distância LiDAR (m),Energia Solar (kW)\n"
            "P-1,-25.51,-54.58,Ipê,-0.1,20\n"
        ).encode("utf-8")
        with self.assertRaisesRegex(DataValidationError, "não pode ser negativa"):
            load_and_validate_assets(BytesIO(csv))

    def test_rejects_duplicate_asset_ids(self):
        csv = (
            "Ativo,Latitude,Longitude,Espécie,Distância LiDAR (m),Energia Solar (kW)\n"
            "P-1,-25.51,-54.58,Ipê,1.2,20\n"
            "P-1,-25.52,-54.59,Eucalipto,2.2,10\n"
        ).encode("utf-8")
        with self.assertRaisesRegex(DataValidationError, "duplicados"):
            load_and_validate_assets(BytesIO(csv))


if __name__ == "__main__":
    unittest.main()
