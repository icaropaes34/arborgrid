"""Construção do mapa operacional em Folium."""

from __future__ import annotations

from html import escape

import folium
import pandas as pd
from folium.plugins import FastMarkerCluster


STATUS_LABEL = {
    "Risco Crítico": "Risco crítico",
    "Alerta Preventivo": "Alerta preventivo",
    "Estável": "Estável",
}


def _safe(value: object) -> str:
    return escape(str(value))


def build_asset_map(
    df: pd.DataFrame,
    center: tuple[float, float],
    reference_points: pd.DataFrame | None = None,
    zoom_start: int = 13,
) -> folium.Map:
    """Cria mapa com base real agrupada e ícones do piloto de risco."""

    asset_map = folium.Map(
        location=list(center),
        zoom_start=zoom_start,
        tiles="CartoDB positron",
        control_scale=True,
    )

    has_reference = reference_points is not None and not reference_points.empty
    if has_reference:
        reference_data = [
            [float(row.Latitude), float(row.Longitude), _safe(row.Ativo)]
            for row in reference_points[["Ativo", "Latitude", "Longitude"]].itertuples(
                index=False
            )
        ]
        reference_callback = """
        function (row) {
          var icon = L.divIcon({
            className: 'arborgrid-reference-point',
            html: '<div style="width:7px;height:7px;border-radius:50%;' +
                  'background:#277da1;border:1px solid white;opacity:.78"></div>',
            iconSize: [7, 7],
            iconAnchor: [3, 3]
          });
          var marker = L.marker(new L.LatLng(row[0], row[1]), {icon: icon});
          marker.bindTooltip('Ponto PS ' + row[2]);
          return marker;
        };
        """
        FastMarkerCluster(
            data=reference_data,
            callback=reference_callback,
            name=f"Base real PS ({len(reference_points):,} exibidos)",
            overlay=True,
            control=True,
            show=True,
        ).add_to(asset_map)

    risk_layer = folium.FeatureGroup(
        name=f"Piloto de risco ({len(df):,} ativos)", overlay=True, control=True, show=True
    )

    for _, row in df.iterrows():
        status = str(row["Status"])
        color = str(row["Cor"])
        popup_html = f"""
        <div style="font-family:Arial,sans-serif;min-width:245px">
          <h4 style="margin:0 0 8px;color:#0b3d2e">{_safe(row['Ativo'])}</h4>
          <b>Status:</b> {_safe(STATUS_LABEL.get(status, status))}<br>
          <b>Critério:</b> {_safe(row.get('Critério Acionado', 'Não informado'))}<br>
          <b>Alimentador:</b> {_safe(row['Alimentador'])}<br>
          <b>Espécie:</b> {_safe(row['Espécie'])}<br>
          <b>Distância LiDAR:</b> {float(row['Distância LiDAR (m)']):.2f} m<br>
          <b>Solar associada:</b> {float(row['Energia Solar (kW)']):.1f} kW<br>
          <b>Inspeção:</b> {_safe(row['Data da Inspeção'])}<br>
          <b>Coordenada:</b> {_safe(row.get('Origem Coordenada', 'Não informada'))}<br>
          <b>Risco:</b> {_safe(row.get('Origem do Risco', 'Não informado'))}<br>
          <b>Fonte:</b> {_safe(row['Fonte dos Dados'])}
        </div>
        """
        folium.Marker(
            location=[float(row["Latitude"]), float(row["Longitude"])],
            tooltip=f"{_safe(row['Ativo'])} — {_safe(status)}",
            popup=folium.Popup(popup_html, max_width=330),
            icon=folium.Icon(color=color, icon="bolt", prefix="fa"),
        ).add_to(risk_layer)

    risk_layer.add_to(asset_map)

    bounds_df = reference_points if has_reference else df
    if bounds_df is not None and len(bounds_df) > 1:
        asset_map.fit_bounds(
            [
                [
                    float(bounds_df["Latitude"].min()),
                    float(bounds_df["Longitude"].min()),
                ],
                [
                    float(bounds_df["Latitude"].max()),
                    float(bounds_df["Longitude"].max()),
                ],
            ],
            padding=(25, 25),
        )

    legend = """
    <div style="position:fixed;bottom:28px;left:28px;z-index:9999;
      background:white;border:1px solid #bbb;border-radius:8px;padding:10px 13px;
      box-shadow:0 2px 8px rgba(0,0,0,.18);font:13px Arial,sans-serif">
      <b>Risco ArborGrid</b><br>
      <span style="color:#277da1">●</span> PS real de referência<br>
      <span style="color:#d7191c">●</span> Crítico<br>
      <span style="color:#f28e2b">●</span> Preventivo<br>
      <span style="color:#2ca25f">●</span> Estável
    </div>
    """
    asset_map.get_root().html.add_child(folium.Element(legend))
    folium.LayerControl(collapsed=True).add_to(asset_map)
    return asset_map
