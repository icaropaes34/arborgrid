"""Painel ArborGrid AI — piloto de Foz do Iguaçu."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from src.data import (
    DataValidationError,
    dataframe_to_csv_bytes,
    load_and_validate_assets,
    load_and_validate_support_points,
)
from src.map_builder import build_asset_map
from src.risk import (
    CRITICAL_WIND_KMH,
    MIN_CLEARANCE_M,
    STORM_PREVENTIVE_CLEARANCE_M,
    STATUS_CRITICAL,
    STATUS_PREVENTIVE,
    apply_risk,
    threatened_solar_kw,
)
from src.weather import fetch_weather
from src.simulation import build_simulated_pilot, stable_sample_points


APP_VERSION = "4.3.0-CLOUD-POWERSHELL"
APP_RELEASE_LABEL = "VERSÃO 4.3 — PRONTA PARA NUVEM"
EXPECTED_REFERENCE_POINTS = 44_486

st.set_page_config(
    page_title="ArborGrid AI v4.3 | Foz do Iguaçu",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
REFERENCE_DATA_PATH = BASE_DIR / "data" / "pontos_suporte_foz.csv"
MODEL_DATA_PATH = BASE_DIR / "data" / "modelo_ativos_reais.csv"

FOZ_CENTER = (-25.5163, -54.5854)
FOZ_WEATHER_LAT = -25.5163
FOZ_WEATHER_LON = -54.5854


def _read_secret() -> str:
    environment_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if environment_key:
        return environment_key
    try:
        return str(st.secrets.get("OPENWEATHER_API_KEY", "")).strip()
    except Exception:
        # O tipo exato varia entre versões do Streamlit quando não há secrets.toml.
        return ""


# Variável global exigida pela integração. Nunca coloque uma chave real no Git.
API_KEY = _read_secret()


@st.cache_data(ttl=600, show_spinner=False)
def get_foz_weather(api_key: str) -> dict[str, object]:
    """Consulta o clima de Foz e mantém o resultado em cache por dez minutos."""

    return fetch_weather(api_key, FOZ_WEATHER_LAT, FOZ_WEATHER_LON)


@st.cache_data(show_spinner=False)
def load_georeferenced_pilot() -> tuple[pd.DataFrame, pd.DataFrame]:
    points = load_and_validate_support_points(REFERENCE_DATA_PATH)
    if len(points) != EXPECTED_REFERENCE_POINTS:
        raise DataValidationError(
            "A base incluída no pacote deveria conter "
            f"{EXPECTED_REFERENCE_POINTS:,} pontos, mas contém {len(points):,}."
        )
    return points, build_simulated_pilot(points, sample_size=500)


def format_number_br(value: float | int, decimals: int = 0) -> str:
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


st.markdown(
    """
    <style>
      .block-container {padding-top: 1.35rem; padding-bottom: 2.5rem;}
      [data-testid="stMetric"] {
        background: linear-gradient(145deg, #ffffff, #f4faf7);
        border: 1px solid #d8e9e1;
        border-radius: 12px;
        padding: 14px;
      }
      .ag-hero {
        border-radius: 16px;
        padding: 18px 22px;
        margin-bottom: 14px;
        color: white;
        background: linear-gradient(110deg, #083d2d 0%, #0a6b4e 58%, #67a62f 100%);
      }
      .ag-hero h1 {margin:0;font-size:2rem;}
      .ag-hero p {margin:.35rem 0 0;opacity:.92;}
      .ag-version {
        display:inline-block;
        margin-top:.65rem;
        padding:.25rem .65rem;
        border:1px solid rgba(255,255,255,.62);
        border-radius:999px;
        background:rgba(255,255,255,.14);
        font-size:.82rem;
        font-weight:700;
        letter-spacing:.03rem;
      }
      .ag-note {
        border-left: 4px solid #0a6b4e;
        background: #f3faf6;
        padding: 10px 14px;
        border-radius: 4px 10px 10px 4px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="ag-hero">
      <h1>⚡ ArborGrid AI — Foz do Iguaçu</h1>
      <p>Priorização preventiva de vegetação próxima à rede, combinando distância LiDAR, contexto de espécie, clima e geração distribuída.</p>
      <span class="ag-version">VERSÃO 4.3 — PRONTA PARA NUVEM · 44.486 COORDENADAS PS</span>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.success(
        f"✅ {APP_RELEASE_LABEL}\n\n"
        f"Build: `{APP_VERSION}`"
    )
    st.header("Operação do piloto")
    st.subheader("Clima de Foz")
    manual_api_key = st.text_input(
        "Chave OpenWeatherMap",
        value="",
        type="password",
        key="openweather_api_key_runtime",
        placeholder="Cole a chave para esta sessão",
        help=(
            "A chave digitada fica apenas na sessão atual e não é gravada no CSV, "
            "no código ou nos downloads."
        ),
    ).strip()
    active_api_key = manual_api_key or API_KEY
    if manual_api_key:
        st.success("Chave recebida para esta sessão.")
    elif API_KEY:
        st.success("Chave carregada do ambiente seguro.")
    else:
        st.caption("Sem chave, o painel usa o fallback climático e continua funcionando.")

    st.divider()
    st.subheader("Ativos do piloto")
    st.caption(
        "O CSV é opcional. Sem upload, serão usados 44.486 pontos PS reais de Foz "
        "e um piloto de risco simulado com 500 pontos."
    )
    uploaded_file = st.file_uploader(
        "Ativos georreferenciados",
        type=["csv"],
        help="Envie um CSV completo no modelo fornecido ou mantenha a base híbrida padrão.",
    )
    st.download_button(
        "Baixar modelo de CSV",
        data=MODEL_DATA_PATH.read_bytes(),
        file_name="modelo_ativos_foz.csv",
        mime="text/csv",
        width="stretch",
    )

    st.divider()
    st.subheader("Painel do júri")
    extreme_storm = st.checkbox("Modo Tempestade Extrema", value=False)
    simulated_wind = None
    if extreme_storm:
        simulated_wind = st.slider(
            "Rajada simulada (km/h)",
            min_value=0,
            max_value=120,
            value=80,
            step=1,
            help="Este valor substitui o clima da API na regra de risco.",
        )

    st.markdown("**Parâmetros do risco**")
    storm_preventive_clearance = st.slider(
        "Faixa preventiva sob vento crítico (m)",
        min_value=float(MIN_CLEARANCE_M),
        max_value=10.0,
        value=float(STORM_PREVENTIVE_CLEARANCE_M),
        step=0.5,
        help=(
            "Com vento acima de 50 km/h, pontos entre 2 m e este limite ficam "
            "laranja. O valor inicial de 5 m é uma hipótese ajustável do MVP."
        ),
    )
    st.caption(
        "Crítico permanece fixo: vento > 50 km/h e LiDAR < 2 m. "
        "A faixa laranja representa projeção preventiva da copa."
    )

    st.divider()
    st.subheader("Visualização espacial")
    show_reference_base = st.checkbox(
        "Mostrar base real de pontos PS",
        value=True,
        help="Os pontos azuis são coordenadas reais; não representam risco calculado.",
    )
    reference_density = st.selectbox(
        "Densidade da base real",
        options=[
            "Recomendada — 5.000 pontos",
            "Leve — 1.000 pontos",
            "Completa — 44.486 pontos",
        ],
        disabled=not show_reference_base,
        help="O agrupamento rápido evita criar dezenas de milhares de ícones individuais.",
    )
    spatial_filter = st.selectbox(
        "Filtrar o piloto de risco",
        options=[
            "Ver todos",
            "Filtrar só Eucaliptos",
            "Filtrar só LiDAR < 2m",
            "Filtrar faixa preventiva da tempestade",
            "Filtrar só Alerta Preventivo",
            "Filtrar só Risco Crítico",
        ],
    )

try:
    if uploaded_file is None:
        reference_points, assets = load_georeferenced_pilot()
        data_mode = "Coordenadas reais + risco simulado"
        uses_real_coordinates = True
        uses_simulated_risk = True
    else:
        reference_points = pd.DataFrame()
        assets = load_and_validate_assets(uploaded_file)
        data_mode = "CSV enviado"
        uses_real_coordinates = False
        uses_simulated_risk = False
except (DataValidationError, ValueError) as exc:
    if uploaded_file is not None:
        st.error(f"Não foi possível usar o CSV: {exc}")
        st.info("Corrija o arquivo ou remova o upload para voltar à base híbrida padrão.")
        st.stop()
    st.error(
        "BASE PS REAL NÃO CARREGADA. Esta versão não usa mais o conjunto antigo "
        "de oito pontos fictícios."
    )
    st.code(f"Arquivo esperado: {REFERENCE_DATA_PATH}")
    st.warning(
        f"Detalhe técnico: {exc}\n\n"
        "Extraia novamente o pacote completo e execute o app.py da pasta nova."
    )
    st.stop()

weather = get_foz_weather(active_api_key)
api_risk_wind = float(weather["risk_wind_kmh"])
risk_wind = float(simulated_wind) if extreme_storm else api_risk_wind
wind_origin = "Simulação do júri" if extreme_storm else str(weather["source"])

scored_assets = apply_risk(assets, risk_wind, storm_preventive_clearance)
critical_count = int((scored_assets["Status"] == STATUS_CRITICAL).sum())
preventive_count = int((scored_assets["Status"] == STATUS_PREVENTIVE).sum())
solar_at_risk = threatened_solar_kw(scored_assets)

if uses_real_coordinates and uses_simulated_risk:
    st.success(
        f"BASE PS REAL CARREGADA: {format_number_br(len(reference_points))} "
        "coordenadas únicas de Foz do Iguaçu."
    )
    st.warning(
        f"Base híbrida auditável: {format_number_br(len(reference_points))} coordenadas PS "
        f"são reais e {format_number_br(len(scored_assets))} pontos formam o piloto. "
        "Espécie, LiDAR e associação com GD são simulados."
    )
elif not uses_simulated_risk:
    st.success(
        f"CSV carregado e validado: {len(scored_assets)} ativos. Confirme em campo "
        "as medições antes de qualquer decisão operacional."
    )

if bool(weather["is_fallback"]):
    st.info(
        f"Clima em fallback: {weather['message']} O modo de tempestade continua disponível."
    )

kpi_points, kpi_wind, kpi_weather, kpi_critical, kpi_preventive, kpi_solar = st.columns(6)
with kpi_points:
    st.metric(
        "Pontos PS em Foz",
        format_number_br(len(reference_points) if not reference_points.empty else len(assets)),
        help="Coordenadas reais disponíveis na base ou quantidade do CSV enviado.",
    )
with kpi_wind:
    st.metric("Rajada considerada", f"{risk_wind:.1f} km/h", help=wind_origin)
with kpi_weather:
    st.metric("Condição em Foz", str(weather["condition"]))
with kpi_critical:
    st.metric("Ativos críticos", critical_count)
with kpi_preventive:
    st.metric(
        "Alertas preventivos",
        preventive_count,
        help=(
            f"Inclui LiDAR < 2 m sem risco crítico e, sob vento > "
            f"{CRITICAL_WIND_KMH:g} km/h, LiDAR < {storm_preventive_clearance:g} m."
        ),
    )
with kpi_solar:
    st.metric(
        "Capacidade Solar Ameaçada (GD)",
        f"{format_number_br(solar_at_risk)} kW",
        help="No piloto padrão, a associação com GD é simulada.",
    )

st.caption(
    f"Clima: {weather['source']} | vento médio {float(weather['average_wind_kmh']):.1f} km/h | "
    f"rajada observada {float(weather['gust_kmh']):.1f} km/h | "
    f"temperatura {float(weather['temperature_c']):.1f} °C | fonte de ativos: {data_mode}."
    f" Faixa preventiva sob tempestade: {storm_preventive_clearance:g} m."
)

if critical_count > 0:
    st.error(
        f"RISCO CRÍTICO: {critical_count} ativo(s) combina(m) rajada acima de 50 km/h "
        "com copa a menos de 2 m da rede. "
        f"Outros {preventive_count} ativo(s) estão em alerta preventivo até "
        f"{storm_preventive_clearance:g} m. Priorize inspeção e coordenação com a concessionária."
    )
elif preventive_count > 0:
    st.warning(
        f"ALERTA PREVENTIVO: {preventive_count} ativo(s) atende(m) à faixa preventiva "
        "do cenário atual — LiDAR menor que 2 m sem combinação crítica ou, sob vento "
        f"acima de 50 km/h, distância menor que {storm_preventive_clearance:g} m. "
        "Planeje inspeção e manejo autorizado."
    )
else:
    st.success("REDE ESTÁVEL: nenhum ativo atende aos critérios crítico ou preventivo.")

st.markdown(
    f"""
    <div class="ag-note">
      <b>Impacto na transição energética:</b> {format_number_br(solar_at_risk)} kW de geração
      distribuída estão associados, no cenário demonstrativo, aos ativos atualmente críticos. A indisponibilidade
      desses recursos pode elevar a necessidade de despacho de fontes de apoio, inclusive
      térmicas fósseis mais emissoras. O número é um indicador de exposição, não uma previsão
      automática de despacho. No piloto padrão, a potência de GD é simulada.
    </div>
    """,
    unsafe_allow_html=True,
)

filtered_assets = scored_assets.copy()
if spatial_filter == "Filtrar só Eucaliptos":
    filtered_assets = filtered_assets[
        filtered_assets["Espécie"].str.contains("Eucalipto", case=False, na=False)
    ]
elif spatial_filter == "Filtrar só LiDAR < 2m":
    filtered_assets = filtered_assets[
        filtered_assets["Distância LiDAR (m)"] < MIN_CLEARANCE_M
    ]
elif spatial_filter == "Filtrar faixa preventiva da tempestade":
    filtered_assets = filtered_assets[
        (filtered_assets["Distância LiDAR (m)"] >= MIN_CLEARANCE_M)
        & (
            filtered_assets["Distância LiDAR (m)"]
            < storm_preventive_clearance
        )
    ]
elif spatial_filter == "Filtrar só Alerta Preventivo":
    filtered_assets = filtered_assets[
        filtered_assets["Status"] == STATUS_PREVENTIVE
    ]
elif spatial_filter == "Filtrar só Risco Crítico":
    filtered_assets = filtered_assets[filtered_assets["Status"] == STATUS_CRITICAL]

st.subheader("Mapa de priorização")
reference_limit_by_label = {
    "Recomendada — 5.000 pontos": 5_000,
    "Leve — 1.000 pontos": 1_000,
    "Completa — 44.486 pontos": None,
}
reference_for_map = pd.DataFrame()
if show_reference_base and not reference_points.empty:
    reference_for_map = stable_sample_points(
        reference_points, reference_limit_by_label[reference_density]
    )

if filtered_assets.empty:
    st.warning("Nenhum ativo do piloto corresponde ao filtro; a base PS pode continuar visível.")

if not filtered_assets.empty or not reference_for_map.empty:
    center_source = filtered_assets if not filtered_assets.empty else reference_for_map
    map_center = (
        float(center_source["Latitude"].mean()),
        float(center_source["Longitude"].mean()),
    )
    foz_map = build_asset_map(
        filtered_assets,
        center=map_center,
        reference_points=reference_for_map,
    )
    st_folium(
        foz_map,
        use_container_width=True,
        height=530,
        returned_objects=[],
        key=(
            f"foz-map-{spatial_filter}-{risk_wind}-"
            f"{storm_preventive_clearance}-{show_reference_base}-{reference_density}"
        ),
    )
    st.caption(
        f"Azul: {format_number_br(len(reference_for_map))} pontos PS reais exibidos em "
        f"agrupamento. Raios: {format_number_br(len(filtered_assets))} pontos do piloto "
        "com atributos de risco."
    )

table_tab, method_tab, deployment_tab = st.tabs(
    ["Dados priorizados", "Como o algoritmo decide", "Próximos passos do piloto"]
)

with table_tab:
    display_columns = [
        "Prioridade",
        "Ativo",
        "Alimentador",
        "Espécie",
        "Distância LiDAR (m)",
        "Energia Solar (kW)",
        "Status",
        "Critério Acionado",
        "Vento Considerado (km/h)",
        "Faixa Preventiva Tempestade (m)",
        "Latitude",
        "Longitude",
        "Data da Inspeção",
        "Fonte dos Dados",
        "Origem Coordenada",
        "Origem do Risco",
    ]
    display_columns = [
        column for column in display_columns if column in scored_assets.columns
    ]
    st.dataframe(
        scored_assets[display_columns],
        width="stretch",
        hide_index=True,
        column_config={
            "Distância LiDAR (m)": st.column_config.NumberColumn(format="%.2f m"),
            "Energia Solar (kW)": st.column_config.NumberColumn(format="%.1f kW"),
            "Vento Considerado (km/h)": st.column_config.NumberColumn(format="%.1f km/h"),
            "Faixa Preventiva Tempestade (m)": st.column_config.NumberColumn(format="%.1f m"),
            "Latitude": st.column_config.NumberColumn(format="%.6f"),
            "Longitude": st.column_config.NumberColumn(format="%.6f"),
        },
    )
    st.download_button(
        "Baixar análise priorizada",
        data=dataframe_to_csv_bytes(scored_assets.drop(columns=["Cor"])),
        file_name="arborgrid_foz_priorizacao.csv",
        mime="text/csv",
    )
    if uses_real_coordinates and REFERENCE_DATA_PATH.exists():
        st.download_button(
            "Baixar os 44.486 pontos PS de Foz",
            data=REFERENCE_DATA_PATH.read_bytes(),
            file_name="pontos_suporte_foz.csv",
            mime="text/csv",
        )

with method_tab:
    st.markdown(
        """
        1. **Risco Crítico:** rajada considerada maior que 50 km/h **e** distância LiDAR menor que 2,0 m.
        2. **Alerta Preventivo de poda:** distância LiDAR menor que 2,0 m, sem a combinação crítica.
        3. **Alerta Preventivo de tempestade:** vento maior que 50 km/h e distância entre 2,0 m e a faixa configurada — 5,0 m por padrão.
        4. **Estável:** todos os demais casos.

        A faixa de 5 m modela preventivamente a oscilação ou projeção da copa sob
        vento forte. É um parâmetro demonstrativo, não uma norma técnica, e precisa
        ser calibrado com espécie, altura, flexibilidade, direção do vento e dados
        históricos da concessionária.

        No MVP, “espécie” contextualiza a inspeção, mas não altera matematicamente a classe.
        Em produção, a probabilidade deve ser calibrada com espécie, altura, inclinação, solo,
        poda anterior, topologia elétrica e histórico de ocorrências.

        **Verdade dos dados no piloto padrão:** identificador PS e coordenadas são reais;
        espécie, distância LiDAR, potência solar e risco derivado são simulados de forma
        determinística. O mesmo PS recebe sempre o mesmo cenário em cada execução.
        """
    )

with deployment_tab:
    st.markdown(
        """
        - Escolha um corredor dentro dos 44.486 pontos PS e valide de 10 a 30 pontos em campo.
        - Colete foto, espécie, distância copa–condutor e data da inspeção.
        - Substitua gradualmente os atributos simulados por medições rastreáveis.
        - Valide falsos positivos com eletricista e profissional de arborização.
        - Use Sentinel-2/Red-Edge e LiDAR como evidências rastreáveis; não apresente classificação simulada como medição real.
        """
    )

st.caption(
    "Protótipo para apoio à decisão. Não autoriza poda, intervenção em rede energizada "
    "nem substitui inspeção técnica e procedimentos da concessionária."
)
