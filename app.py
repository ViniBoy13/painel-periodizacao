from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

AZUL, LARANJA = "#2a78d6", "#eb6834"
DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

st.set_page_config(page_title="Periodização 10 km", page_icon="🏃", layout="wide")


@st.cache_data
def carregar() -> pd.DataFrame:
    return pd.read_csv(Path(__file__).parent / "plano.csv")


def fmt_pace(p: float) -> str:
    m, s = divmod(round(p * 60), 60)
    return f"{m}:{s:02d}"


plano = carregar()

with st.sidebar:
    st.header("Macrociclo")
    inicio = st.date_input("Início da semana 1", date(2026, 12, 7), format="DD/MM/YYYY",
                           help="O trabalho não define a data de início. Ajuste aqui.")
    inicio -= timedelta(days=inicio.weekday())
    atual = min(max((date.today() - inicio).days // 7 + 1, 1), 52)
    semana = st.slider("Semana em análise", 1, 52, atual)
    meta = st.slider("Meta nos 10 km (min)", 48.0, 50.0, 50.0, 0.5)

prova = inicio + timedelta(weeks=49, days=5)  # sábado da semana 50
s = plano.iloc[semana - 1]

st.title("Preparação para os 10 km")
st.caption("Homem, 20 anos, 70 kg, 175 cm · iniciante na corrida · modelo linear-ondulatório de 52 semanas (UFRGS/ESEFID)")

c = st.columns(4)
c[0].metric("Dias até a prova alvo", max((prova - date.today()).days, 0), help=f"Estimada para {prova:%d/%m/%Y}")
c[1].metric("Semana em análise", f"{semana} / 52")
c[2].metric("Volume da semana", f"{s.volume_km:g} km",
            f"{(s.volume_km / plano.volume_km[semana - 2] - 1):+.0%} vs. anterior" if semana > 1 else None, delta_color="off")
c[3].metric("Pace alvo", f"{fmt_pace(meta / 10)} /km")

abas = st.tabs(["Macrociclo", "Semana", "Sujeito e zonas", "Monitoramento"])


def grafico(series, titulo_y):
    fig = go.Figure()
    for coluna, nome, cor, tipo in series:
        fig.add_trace(go.Scatter(x=plano.semana, y=plano[coluna], name=nome, mode="lines+markers",
                                 line=dict(color=cor, width=2, dash=tipo), marker_size=6))
        cores = {"PPG": AZUL, "PPE": LARANJA, "PC": "#e34948", "PT": "#888888"}
    for fase, g in plano.groupby("fase", sort=False):
        sigla = fase.split(" (")[0]  # ex.: "PPG I"
        fig.add_vrect(x0=g.semana.min() - 0.5, x1=g.semana.max() + 0.5,
                      fillcolor=cores[sigla.split()[0]], opacity=0.10, line_width=0, layer="below",
                      annotation_text=sigla, annotation_position="bottom left")
    fig.add_vline(x=semana, line_width=8, line_color="gray", opacity=0.25)
    for x, texto in [(24, "Prova controle"), (50, "Prova alvo")]:
        fig.add_vline(x=x, line_dash="dot", line_width=1, line_color="gray",
                      annotation_text=texto, annotation_position="top left")
    fig.update_layout(hovermode="x unified", yaxis_title=titulo_y, xaxis_title="Semana", height=340,
                      margin=dict(t=30, b=10), legend=dict(orientation="h", y=1.2))
    fig.update_yaxes(rangemode="tozero")
    return fig


with abas[0]:
    st.subheader("Volume e longão semanal")
    st.plotly_chart(grafico([("volume_km", "Volume total", AZUL, "solid"), ("longo_km", "Treino longo", LARANJA, "dash")], "km"), width="stretch")
    st.subheader("Intensidade relativa")
    st.plotly_chart(grafico([("intensidade_pct", "Intensidade", AZUL, "solid")], "%"), width="stretch")
    st.caption("Intensidade: valores aproximados, lidos da Figura 8.1. A faixa cinza marca a semana em análise.")
    with st.expander("Tabela completa das 52 semanas"):
        st.dataframe(plano, hide_index=True, width="stretch")
        st.download_button("Baixar CSV", plano.to_csv(index=False), "plano.csv", "text/csv")

with abas[1]:
    ini = inicio + timedelta(weeks=semana - 1)
    st.subheader(f"Semana {semana}: {s.tipo}")
    st.write(f"{ini:%d/%m/%Y} a {ini + timedelta(days=6):%d/%m/%Y} · Macrociclo {s.macrociclo} · {s.fase} · {s.mesociclo}")
    a, b = st.columns(2)
    a.metric("Treino longo", f"{s.longo_km:g} km")
    b.metric("Intensidade relativa (aprox.)", f"{s.intensidade_pct}%")
    st.markdown(f"**Distribuição de intensidade:** {s.distribuicao}\n\n**Força:** {s.forca}")
    corrida = "Terça, quinta e sábado" if semana <= 8 else "Terça, quarta, quinta e sábado" if semana <= 24 or 27 <= semana <= 50 else None
    if corrida:
        st.markdown(f"**Dias de corrida:** {corrida} · **Força:** terça e quinta")
    if semana == 36:
        st.subheader("Microciclo detalhado (exemplo da seção 6)")
        treinos = [
            "Descanso total",
            "HIIT Z4: 10' aquec. + 5 x 1.000 m a 4:55/km (pausa 2') + 10' desaquec. (9 km). Força: agachamento, passada, elevação pélvica, panturrilha (3x8, 75% 1RM)",
            "Rodagem de 45' em Z2 a 6:20/km (7 km) + mobilidade de quadril",
            "Tempo run: 10' aquec. + 20' a 5:35/km + 10' desaquec. (8 km). Força: supino, remada, prancha, saltos unipodais (3x10)",
            "Descanso ativo, liberação miofascial e alongamento",
            "Longão de 14 km: 11 km em Z2 + 3 km a 5:05/km",
            "Caminhada leve"]
        st.table(pd.DataFrame({"Treino": treinos}, index=DIAS))
    else:
        st.info("O trabalho detalha o dia a dia apenas da semana 36.")

with abas[2]:
    st.subheader("Linha de base (semana 0)")
    dist = st.number_input("Teste de Cooper: distância em 12 min (m)", 1000, 4000, 2250, 50)
    vp = st.number_input("Velocidade de pico, VP (km/h)", (((dist / 2) / 100) * 0.1) + ((dist / 2) / 100))
    vla = 1.014 * vp - 3.520
    a, b, c_ = st.columns(3)
    a.metric("VO2máx (Cooper)", f"{(dist - 504.9) / 44.73:.1f} mL/kg/min")
    b.metric("VLA (Rodrigues et al.)", f"{vla:.2f} km/h", help=f"Pace {fmt_pace(60 / vla)} /km")
    c_.metric("IMC", f"{70 / 1.75 ** 2:.1f}")
    st.subheader("Zonas de intensidade")
    fcmax = st.number_input("FC máxima (bpm)", 150, 220, 198)
    faixa = lambda a, b: f"{round(fcmax * a)} a {round(fcmax * b)}"
    pace = lambda pct: fmt_pace(60 / (vla * pct))
    st.table(pd.DataFrame([
        ["Recuperação / trote", "< 63%", f"< {round(fcmax * .63)}", "1-2", f"> {pace(.80)}"],
        ["Base aeróbia", "64-76%", faixa(.64, .76), "3-4", f"{pace(.95)} a {pace(.85)}"],
        ["Tempo run / limiar 1", "77-85%", faixa(.77, .85), "5-6", f"{pace(1.02)} a {pace(.98)}"],
        ["HIIT / limiar 2", "86-95%", faixa(.86, .95), "7-8", f"{pace(1.15)} a {pace(1.05)}"],
        ["SIT / tiro curto", "> 95%", f"> {round(fcmax * .95)}", "9-10", "< 4:20"],
    ], columns=["Zona", "% FCmáx", "bpm", "PSE", "Pace (min/km)"], index=["Z1", "Z2", "Z3", "Z4", "Z5"]))
    st.caption("Percentuais, PSE e paces conforme a seção 4.2; os bpm são calculados a partir da FC máxima.")

with abas[3]:
    st.subheader("Carga interna (sRPE, Foster 1998)")
    st.caption("Preencha PSE (0 a 10) e duração. Dias de descanso ficam em zero. Os dados não são salvos ao fechar a página.")
    diario = st.data_editor(pd.DataFrame({"Dia": DIAS, "PSE": 0, "Duração (min)": 0}), hide_index=True,
                            width="stretch", disabled=["Dia"], key=f"diario_{semana}",
                            column_config={"PSE": st.column_config.NumberColumn(min_value=0, max_value=10, required=True),
                                           "Duração (min)": st.column_config.NumberColumn(min_value=0, max_value=600, required=True)})
    cargas = diario["PSE"] * diario["Duração (min)"]
    total, desvio = cargas.sum(), cargas.std()
    mono = cargas.mean() / desvio if desvio > 0 else None
    a, b, c_ = st.columns(3)
    a.metric("Carga semanal", f"{total:.0f} UA")
    b.metric("Monotonia", f"{mono:.2f}" if mono is not None else "—")
    c_.metric("Strain", f"{total * mono:.0f}" if mono is not None else "—")
    if mono is not None and mono > 2:
        st.warning("⚠️ Monotonia acima de 2,0: varie mais a carga entre os dias.")
    anterior = st.number_input("Carga total da semana anterior (UA)", 0, 20000, 0, 50)
    if anterior and total and abs(total / anterior - 1) > 0.15:
        st.warning(f"⚠️ Carga variou {total / anterior - 1:+.0%} (o plano evita mais de 15%).")

    st.subheader("Sinais de fadiga")
    a, b = st.columns(2)
    fc = a.number_input("FC de repouso hoje (basal: 68)", 35, 120, 68)
    ck = b.number_input("CK (U/L), se medida", 0, 5000, 0)
    queda_vfc = a.checkbox("Queda acentuada de rMSSD / SD1")
    queda_tc = b.checkbox("Razão T:C caiu mais de 30% do basal")
    if fc - 68 >= 5 and queda_vfc:
        st.error("🛑 Fadiga autonômica: hoje apenas Z1 ou repouso total.")
    elif fc - 68 >= 5 or queda_vfc:
        st.warning("⚠️ Um sinal autonômico alterado: acompanhe de perto.")
    if ck > 500:
        st.error("🛑 CK acima de 500 U/L: adaptar o volume de treino.")
    if queda_tc:
        st.warning("⚠️ Predomínio catabólico: rever carga e recuperação.")
