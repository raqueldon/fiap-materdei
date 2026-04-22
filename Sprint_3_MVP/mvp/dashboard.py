import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MaterDei Predict — No-Show Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE = Path(__file__).parent / "outputs"

# ── Estilo ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #0d0d0d; }
[data-testid="stHeader"] { background: transparent; }
section[data-testid="stSidebar"] { background: #111; }
.block-container { padding: 1.2rem 2rem 2rem; }

.kpi-card {
    background: #111;
    border: 1px solid #1e1e1e;
    border-radius: 10px;
    padding: 16px 18px;
    position: relative;
    overflow: hidden;
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
}
.kpi-red::before   { background: linear-gradient(90deg, #ef4444, #f97316); }
.kpi-green::before { background: linear-gradient(90deg, #22c55e, #06b6d4); }
.kpi-blue::before  { background: linear-gradient(90deg, #3b82f6, #06b6d4); }
.kpi-amber::before { background: linear-gradient(90deg, #f59e0b, #ef4444); }

.kpi-label { font-size: 0.62rem; color: #444; text-transform: uppercase;
             letter-spacing: .08em; margin-bottom: 4px; }
.kpi-value { font-size: 1.8rem; font-weight: 700; color: #f5f5f5; line-height: 1.1; }
.kpi-sub   { font-size: 0.62rem; color: #555; margin-top: 2px; }

h1, h2, h3 { color: #f5f5f5 !important; }
.stDataFrame { background: #111; }
div[data-testid="stMetric"] { background: #111; border-radius: 8px; padding: 8px; }

.section-title {
    font-size: 0.62rem; color: #3a3a3a; text-transform: uppercase;
    letter-spacing: .08em; font-weight: 600; margin-bottom: 4px;
}
</style>
""", unsafe_allow_html=True)

# ── Dados ─────────────────────────────────────────────────────────────────────
@st.cache_data
def load():
    kpi        = pd.read_csv(BASE / "kpi_summary.csv")
    antec      = pd.read_csv(BASE / "noshow_por_antecedencia.csv")
    dia        = pd.read_csv(BASE / "noshow_por_dia_semana.csv")
    faixa      = pd.read_csv(BASE / "noshow_por_faixa_etaria.csv")
    bairro     = pd.read_csv(BASE / "noshow_por_bairro.csv")
    sms        = pd.read_csv(BASE / "noshow_por_sms.csv")
    comorbid   = pd.read_csv(BASE / "noshow_por_comorbidade.csv")
    lista      = pd.read_csv(BASE / "lista_atencao_alto_risco.csv")
    return kpi, antec, dia, faixa, bairro, sms, comorbid, lista

kpi, antec, dia, faixa, bairro, sms, comorbid, lista = load()

# ── Ordenação antecedência ────────────────────────────────────────────────────
ANTEC_ORDER = ["Mesmo dia", "1-3 dias", "4-7 dias", "8-15 dias", "16-30 dias", "30+ dias"]
antec["antecedencia"] = pd.Categorical(antec["antecedencia"], categories=ANTEC_ORDER, ordered=True)
antec = antec.sort_values("antecedencia")

DIA_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
DIA_PT    = {"Monday":"Seg", "Tuesday":"Ter", "Wednesday":"Qua",
             "Thursday":"Qui", "Friday":"Sex", "Saturday":"Sáb"}
dia["dia_semana"] = pd.Categorical(dia["dia_semana"], categories=DIA_ORDER, ordered=True)
dia = dia.sort_values("dia_semana")
dia["dia_pt"] = dia["dia_semana"].map(DIA_PT)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("## 🏥 MaterDei Predict — No-Show Dashboard")
st.markdown("<div style='color:#555;font-size:.8rem;margin-top:-12px;margin-bottom:16px'>MVP Concierge · Sprint 3 · Grupo 78 · 2TSCOR</div>", unsafe_allow_html=True)

# ── KPIs ──────────────────────────────────────────────────────────────────────
k = kpi.iloc[0]
alto_risco = len(lista[lista["risco"] == "Alto"])

c1, c2, c3, c4 = st.columns(4)

def kpi_card(col, label, value, sub, color):
    col.markdown(f"""
    <div class="kpi-card kpi-{color}">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-sub">{sub}</div>
    </div>""", unsafe_allow_html=True)

kpi_card(c1, "Taxa de No-Show",   f"{k['taxa_noshow_pct']:.2f}%",  "do total de agendamentos", "red")
kpi_card(c2, "Taxa de Ocupação",  f"{k['taxa_ocupacao_pct']:.2f}%", "comparecimentos",           "green")
kpi_card(c3, "Total Agendamentos",f"{k['total_agendamentos']:,}".replace(",","."), "registros analisados", "blue")
kpi_card(c4, "Lista de Atenção",  f"{alto_risco:,}".replace(",","."), "pacientes alto risco (≥ 5 pts)", "amber")

st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

# ── Gráficos linha 1 ──────────────────────────────────────────────────────────
g1, g2 = st.columns([3, 2])

with g1:
    st.markdown("<div class='section-title'>No-Show por Antecedência do Agendamento</div>", unsafe_allow_html=True)
    fig = px.bar(
        antec, x="antecedencia", y="taxa_noshow_pct",
        text="taxa_noshow_pct",
        color="taxa_noshow_pct",
        color_continuous_scale=["#22c55e", "#f59e0b", "#ef4444"],
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                      marker_line_width=0)
    fig.update_layout(
        paper_bgcolor="#111", plot_bgcolor="#111",
        font_color="#9ca3af", font_size=11,
        margin=dict(t=10, b=0, l=0, r=0),
        xaxis=dict(title="", gridcolor="#1a1a1a", tickfont_color="#666"),
        yaxis=dict(title="% No-Show", gridcolor="#1a1a1a", tickfont_color="#666"),
        coloraxis_showscale=False,
        height=260,
    )
    st.plotly_chart(fig, use_container_width=True)

with g2:
    st.markdown("<div class='section-title'>No-Show por Dia da Semana</div>", unsafe_allow_html=True)
    fig2 = px.bar(
        dia, x="dia_pt", y="taxa_noshow_pct",
        text="taxa_noshow_pct",
        color_discrete_sequence=["#3b82f6"],
    )
    fig2.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                       marker_line_width=0)
    fig2.update_layout(
        paper_bgcolor="#111", plot_bgcolor="#111",
        font_color="#9ca3af", font_size=11,
        margin=dict(t=10, b=0, l=0, r=0),
        xaxis=dict(title="", gridcolor="#1a1a1a", tickfont_color="#666"),
        yaxis=dict(title="% No-Show", gridcolor="#1a1a1a", tickfont_color="#666"),
        height=260,
    )
    st.plotly_chart(fig2, use_container_width=True)

# ── Gráficos linha 2 ──────────────────────────────────────────────────────────
g3, g4, g5 = st.columns([2, 2, 1])

with g3:
    st.markdown("<div class='section-title'>No-Show por Faixa Etária</div>", unsafe_allow_html=True)
    fig3 = px.bar(
        faixa, x="taxa_noshow_pct", y="faixa_etaria",
        orientation="h", text="taxa_noshow_pct",
        color="taxa_noshow_pct",
        color_continuous_scale=["#3b82f6", "#f97316", "#ef4444"],
    )
    fig3.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                       marker_line_width=0)
    fig3.update_layout(
        paper_bgcolor="#111", plot_bgcolor="#111",
        font_color="#9ca3af", font_size=11,
        margin=dict(t=10, b=0, l=60, r=20),
        xaxis=dict(title="% No-Show", gridcolor="#1a1a1a", tickfont_color="#666"),
        yaxis=dict(title="", gridcolor="#1a1a1a", tickfont_color="#bbb"),
        coloraxis_showscale=False,
        height=260,
    )
    st.plotly_chart(fig3, use_container_width=True)

with g4:
    st.markdown("<div class='section-title'>Top 15 Bairros por Taxa de No-Show</div>", unsafe_allow_html=True)
    top_bairros = (bairro[bairro["total"] >= 30]
                   .nlargest(15, "taxa_noshow_pct")
                   .sort_values("taxa_noshow_pct"))
    fig4 = px.bar(
        top_bairros, x="taxa_noshow_pct", y="bairro",
        orientation="h", text="taxa_noshow_pct",
        color_discrete_sequence=["#ef4444"],
    )
    fig4.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                       marker_line_width=0)
    fig4.update_layout(
        paper_bgcolor="#111", plot_bgcolor="#111",
        font_color="#9ca3af", font_size=10,
        margin=dict(t=10, b=0, l=0, r=30),
        xaxis=dict(title="% No-Show", gridcolor="#1a1a1a", tickfont_color="#666"),
        yaxis=dict(title="", tickfont=dict(size=9, color="#bbb")),
        height=260,
    )
    st.plotly_chart(fig4, use_container_width=True)

with g5:
    st.markdown("<div class='section-title'>Impacto do SMS</div>", unsafe_allow_html=True)
    fig5 = px.pie(
        sms, names="SMS_received", values="taxa_noshow_pct",
        color_discrete_sequence=["#3b82f6", "#ef4444"],
        hole=0.55,
    )
    fig5.update_traces(
        textinfo="label+percent",
        textfont_size=10,
        textfont_color="#ccc",
    )
    fig5.update_layout(
        paper_bgcolor="#111",
        font_color="#9ca3af",
        margin=dict(t=10, b=0, l=0, r=0),
        legend=dict(font_color="#666", bgcolor="rgba(0,0,0,0)"),
        height=260,
        showlegend=False,
        annotations=[dict(
            text="No-Show<br>SMS", x=0.5, y=0.5,
            font_size=10, font_color="#555",
            showarrow=False
        )]
    )
    st.plotly_chart(fig5, use_container_width=True)
    st.markdown(
        "<div style='font-size:.6rem;color:#555;text-align:center;margin-top:-10px'>"
        "Paradoxo: SMS enviado<br>a pacientes já de risco</div>",
        unsafe_allow_html=True
    )

# ── Comorbidades ──────────────────────────────────────────────────────────────
st.markdown("<div class='section-title' style='margin-top:4px'>No-Show por Comorbidade</div>", unsafe_allow_html=True)
fig6 = px.bar(
    comorbid, x="comorbidade", y="taxa_noshow_pct",
    color="possui", barmode="group",
    text="taxa_noshow_pct",
    color_discrete_map={"Sim": "#ef4444", "Não": "#3b82f6"},
)
fig6.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                   marker_line_width=0)
fig6.update_layout(
    paper_bgcolor="#111", plot_bgcolor="#111",
    font_color="#9ca3af", font_size=11,
    margin=dict(t=10, b=0, l=0, r=0),
    xaxis=dict(title="", gridcolor="#1a1a1a", tickfont_color="#bbb"),
    yaxis=dict(title="% No-Show", gridcolor="#1a1a1a", tickfont_color="#666"),
    legend=dict(title="Possui", font_color="#888", bgcolor="rgba(0,0,0,0)"),
    height=220,
)
st.plotly_chart(fig6, use_container_width=True)

# ── Lista de Atenção ──────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 🚨 Lista de Atenção — Pacientes Alto Risco")
st.markdown("<div style='color:#555;font-size:.75rem;margin-top:-10px;margin-bottom:12px'>Pacientes com maior probabilidade de no-show — use para contato manual antes da consulta</div>", unsafe_allow_html=True)

# Filtros
fc1, fc2, fc3, fc4 = st.columns([2, 1, 1, 1])
with fc1:
    busca = st.text_input("🔍 Buscar bairro ou ID", placeholder="ex: JARDIM DA PENHA")
with fc2:
    risco_filtro = st.selectbox("Risco", ["Todos", "Alto", "Médio", "Baixo"])
with fc3:
    sms_filtro = st.selectbox("SMS", ["Todos", "Sim", "Não"])
with fc4:
    n_linhas = st.selectbox("Exibir", [50, 100, 200, 500], index=0)

df = lista.copy()
df["SMS_received"] = df["SMS_received"].map({1: "Sim", 0: "Não"})
df["AppointmentDay"] = pd.to_datetime(df["AppointmentDay"]).dt.strftime("%d/%m/%Y")
df["PatientId"] = df["PatientId"].astype(str).str.split(".").str[0]

if busca:
    mask = (
        df["Neighbourhood"].str.contains(busca, case=False, na=False) |
        df["AppointmentID"].astype(str).str.contains(busca, na=False)
    )
    df = df[mask]

if risco_filtro != "Todos":
    df = df[df["risco"] == risco_filtro]

if sms_filtro != "Todos":
    df = df[df["SMS_received"] == sms_filtro]

df_show = df.head(n_linhas)[[
    "PatientId", "AppointmentID", "Age", "Neighbourhood",
    "AppointmentDay", "lead_time", "SMS_received", "risk_score", "risco"
]].rename(columns={
    "PatientId": "Paciente ID",
    "AppointmentID": "Agendamento ID",
    "Age": "Idade",
    "Neighbourhood": "Bairro",
    "AppointmentDay": "Data Consulta",
    "lead_time": "Lead (dias)",
    "SMS_received": "SMS",
    "risk_score": "Score",
    "risco": "Risco",
})

def color_risco(val):
    colors = {"Alto": "color:#ef4444;font-weight:600",
              "Médio": "color:#f59e0b;font-weight:600",
              "Baixo": "color:#22c55e;font-weight:600"}
    return colors.get(val, "")

st.markdown(f"<div style='color:#555;font-size:.72rem;margin-bottom:6px'>Exibindo {len(df_show)} de {len(df)} pacientes filtrados</div>", unsafe_allow_html=True)

st.dataframe(
    df_show.style.map(color_risco, subset=["Risco"]),
    use_container_width=True,
    height=420,
)

# Download
csv_bytes = df[["PatientId","AppointmentID","Age","Neighbourhood",
                "AppointmentDay","lead_time","SMS_received","risk_score","risco"]].to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇ Exportar lista filtrada (CSV)",
    data=csv_bytes,
    file_name="lista_atencao_filtrada.csv",
    mime="text/csv",
)

# ── Rodapé ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='color:#333;font-size:.65rem;text-align:center'>"
    "MaterDei Predict · MVP Concierge · Sprint 3 · Grupo 78 · 2TSCOR · "
    "Dataset: KaggleV2-May-2016 (110.527 agendamentos)"
    "</div>",
    unsafe_allow_html=True
)
