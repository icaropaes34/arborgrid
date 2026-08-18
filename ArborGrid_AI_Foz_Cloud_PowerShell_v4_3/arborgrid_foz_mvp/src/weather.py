"""Cliente resiliente para o clima atual do OpenWeatherMap."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import requests


OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


@dataclass(frozen=True)
class WeatherReading:
    average_wind_kmh: float
    gust_kmh: float
    risk_wind_kmh: float
    condition: str
    temperature_c: float
    rain_1h_mm: float
    source: str
    is_fallback: bool
    message: str
    observed_at_utc: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _fallback(message: str) -> dict[str, object]:
    """Mantém o painel funcional e torna explícita a ausência de dado ao vivo."""

    average = 18.0
    gust = 28.0
    return WeatherReading(
        average_wind_kmh=average,
        gust_kmh=gust,
        risk_wind_kmh=max(average, gust),
        condition="Fallback local — clima não está ao vivo",
        temperature_c=24.0,
        rain_1h_mm=0.0,
        source="Fallback seguro",
        is_fallback=True,
        message=message,
        observed_at_utc=datetime.now(timezone.utc).isoformat(),
    ).to_dict()


def fetch_weather(
    api_key: str,
    latitude: float,
    longitude: float,
    timeout_seconds: float = 8.0,
) -> dict[str, object]:
    """Busca vento, rajada, condição, temperatura e chuva para uma coordenada.

    A rajada nem sempre vem no payload. Nesse caso, o vento médio é usado como
    substituto. Toda falha de rede, autenticação ou formato retorna fallback.
    """

    if not api_key or not api_key.strip():
        return _fallback("Defina OPENWEATHER_API_KEY para ativar o clima ao vivo.")

    params = {
        "lat": latitude,
        "lon": longitude,
        "appid": api_key.strip(),
        "units": "metric",
        "lang": "pt_br",
    }

    try:
        response = requests.get(
            OPENWEATHER_URL,
            params=params,
            timeout=(3.05, timeout_seconds),
        )
        response.raise_for_status()
        payload = response.json()

        average_wind_kmh = float(payload["wind"]["speed"]) * 3.6
        gust_ms = payload["wind"].get("gust", payload["wind"]["speed"])
        gust_kmh = float(gust_ms) * 3.6
        weather_items = payload.get("weather") or [{}]
        condition = str(weather_items[0].get("description", "Não informada")).capitalize()
        temperature_c = float(payload.get("main", {}).get("temp", 0.0))
        rain_1h_mm = float(payload.get("rain", {}).get("1h", 0.0))
        observed_timestamp = payload.get("dt")
        if observed_timestamp:
            observed_at = datetime.fromtimestamp(
                int(observed_timestamp), tz=timezone.utc
            ).isoformat()
        else:
            observed_at = datetime.now(timezone.utc).isoformat()

        return WeatherReading(
            average_wind_kmh=round(average_wind_kmh, 1),
            gust_kmh=round(gust_kmh, 1),
            risk_wind_kmh=round(max(average_wind_kmh, gust_kmh), 1),
            condition=condition,
            temperature_c=round(temperature_c, 1),
            rain_1h_mm=round(rain_1h_mm, 1),
            source="OpenWeatherMap",
            is_fallback=False,
            message="Clima ao vivo carregado com sucesso.",
            observed_at_utc=observed_at,
        ).to_dict()
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        return _fallback(
            f"Falha ao consultar o OpenWeatherMap ({exc.__class__.__name__})."
        )

