import pandas as pd
import numpy as np
from pathlib import Path

INPUT_CSV = Path(__file__).parent.parent / "KaggleV2-May-2016.csv" / "KaggleV2-May-2016.csv"
OUTPUT_DIR = Path(__file__).parent / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)


def load_and_clean(path):
    df = pd.read_csv(path)

    df["ScheduledDay"] = pd.to_datetime(df["ScheduledDay"], utc=True).dt.tz_localize(None)
    df["AppointmentDay"] = pd.to_datetime(df["AppointmentDay"], utc=True).dt.tz_localize(None)

    df["no_show"] = (df["No-show"] == "Yes").astype(int)
    df["lead_time"] = (df["AppointmentDay"] - df["ScheduledDay"]).dt.days
    df["lead_time"] = df["lead_time"].clip(lower=0)

    df["lead_time_bucket"] = pd.cut(
        df["lead_time"],
        bins=[-1, 0, 3, 7, 15, 30, 999],
        labels=["Mesmo dia", "1-3 dias", "4-7 dias", "8-15 dias", "16-30 dias", "30+ dias"],
    )

    df["appointment_weekday"] = df["AppointmentDay"].dt.day_name()
    df["appointment_month"] = df["AppointmentDay"].dt.month
    df["scheduled_weekday"] = df["ScheduledDay"].dt.day_name()

    df["risk_score"] = (
        (df["lead_time"] > 7).astype(int) * 2
        + (df["SMS_received"] == 0).astype(int) * 2
        + df["Scholarship"]
        + df["Alcoholism"] * 2
        + (df["Age"] < 30).astype(int)
        + (df["Hipertension"] + df["Diabetes"]) * 0
    )

    return df


def kpi_summary(df):
    total = len(df)
    no_shows = df["no_show"].sum()
    shows = total - no_shows
    noshow_rate = no_shows / total * 100
    occupation_rate = shows / total * 100

    summary = pd.DataFrame([{
        "total_agendamentos": total,
        "comparecimentos": int(shows),
        "faltas": int(no_shows),
        "taxa_noshow_pct": round(noshow_rate, 2),
        "taxa_ocupacao_pct": round(occupation_rate, 2),
    }])
    return summary


def by_lead_time(df):
    result = (
        df.groupby("lead_time_bucket", observed=True)["no_show"]
        .agg(total="count", faltas="sum")
        .assign(taxa_noshow_pct=lambda x: round(x["faltas"] / x["total"] * 100, 2))
        .reset_index()
        .rename(columns={"lead_time_bucket": "antecedencia"})
    )
    return result


def by_weekday(df):
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    result = (
        df[df["appointment_weekday"].isin(order)]
        .groupby("appointment_weekday")["no_show"]
        .agg(total="count", faltas="sum")
        .assign(taxa_noshow_pct=lambda x: round(x["faltas"] / x["total"] * 100, 2))
        .reindex(order)
        .reset_index()
        .rename(columns={"appointment_weekday": "dia_semana"})
    )
    return result


def by_gender(df):
    result = (
        df.groupby("Gender")["no_show"]
        .agg(total="count", faltas="sum")
        .assign(taxa_noshow_pct=lambda x: round(x["faltas"] / x["total"] * 100, 2))
        .reset_index()
        .rename(columns={"Gender": "genero"})
    )
    return result


def by_neighbourhood(df):
    result = (
        df.groupby("Neighbourhood")["no_show"]
        .agg(total="count", faltas="sum")
        .assign(taxa_noshow_pct=lambda x: round(x["faltas"] / x["total"] * 100, 2))
        .reset_index()
        .rename(columns={"Neighbourhood": "bairro"})
        .sort_values("taxa_noshow_pct", ascending=False)
    )
    return result


def by_age_group(df):
    df = df.copy()
    df["faixa_etaria"] = pd.cut(
        df["Age"],
        bins=[0, 12, 17, 29, 44, 59, 150],
        labels=["Criança (0-12)", "Adolescente (13-17)", "Jovem (18-29)",
                "Adulto (30-44)", "Meia-idade (45-59)", "Idoso (60+)"],
    )
    result = (
        df.groupby("faixa_etaria", observed=True)["no_show"]
        .agg(total="count", faltas="sum")
        .assign(taxa_noshow_pct=lambda x: round(x["faltas"] / x["total"] * 100, 2))
        .reset_index()
    )
    return result


def by_sms(df):
    result = (
        df.groupby("SMS_received")["no_show"]
        .agg(total="count", faltas="sum")
        .assign(taxa_noshow_pct=lambda x: round(x["faltas"] / x["total"] * 100, 2))
        .reset_index()
    )
    result["SMS_received"] = result["SMS_received"].map({0: "Sem SMS", 1: "Com SMS"})
    return result


def by_comorbidity(df):
    rows = []
    for col, label in [("Hipertension", "Hipertensão"), ("Diabetes", "Diabetes"),
                       ("Alcoholism", "Alcoolismo"), ("Scholarship", "Bolsa Família")]:
        for val in [0, 1]:
            sub = df[df[col] == val]
            rows.append({
                "comorbidade": label,
                "possui": "Sim" if val else "Não",
                "total": len(sub),
                "faltas": int(sub["no_show"].sum()),
                "taxa_noshow_pct": round(sub["no_show"].mean() * 100, 2),
            })
    return pd.DataFrame(rows)


def attention_list(df, top_n=500):
    high_risk = (
        df[df["no_show"] == 0]  # only future/unconfirmed — in production filter by future date
        .copy()
        .sort_values("risk_score", ascending=False)
        .head(top_n)[
            ["PatientId", "AppointmentID", "Gender", "Age", "Neighbourhood",
             "AppointmentDay", "lead_time", "SMS_received", "Scholarship",
             "Hipertension", "Diabetes", "Alcoholism", "risk_score"]
        ]
    )
    high_risk["risco"] = pd.cut(
        high_risk["risk_score"],
        bins=[-1, 1, 3, 999],
        labels=["Baixo", "Médio", "Alto"],
    )
    return high_risk


def main():
    print("Carregando e limpando dados...")
    df = load_and_clean(INPUT_CSV)
    print(f"  {len(df):,} registros carregados.")

    exports = {
        "kpi_summary": kpi_summary(df),
        "noshow_por_antecedencia": by_lead_time(df),
        "noshow_por_dia_semana": by_weekday(df),
        "noshow_por_genero": by_gender(df),
        "noshow_por_bairro": by_neighbourhood(df),
        "noshow_por_faixa_etaria": by_age_group(df),
        "noshow_por_sms": by_sms(df),
        "noshow_por_comorbidade": by_comorbidity(df),
        "lista_atencao_alto_risco": attention_list(df),
        "dataset_completo": df.drop(columns=["No-show"]),
    }

    for name, frame in exports.items():
        path = OUTPUT_DIR / f"{name}.csv"
        frame.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"  Exportado: {path.name} ({len(frame):,} linhas)")

    print("\nAnalise concluida. Arquivos em:", OUTPUT_DIR)
    _print_highlights(exports)


def _print_highlights(exports):
    kpi = exports["kpi_summary"].iloc[0]
    print("\n=== KPIs GERAIS ===")
    print(f"  Total de agendamentos : {kpi['total_agendamentos']:,}")
    print(f"  Taxa de No-Show       : {kpi['taxa_noshow_pct']}%")
    print(f"  Taxa de Ocupacao      : {kpi['taxa_ocupacao_pct']}%")

    print("\n=== NO-SHOW POR ANTECEDÊNCIA ===")
    print(exports["noshow_por_antecedencia"].to_string(index=False))

    print("\n=== TOP 5 BAIRROS COM MAIOR NO-SHOW ===")
    print(exports["noshow_por_bairro"].head(5).to_string(index=False))

    print("\n=== IMPACTO DO SMS ===")
    print(exports["noshow_por_sms"].to_string(index=False))


if __name__ == "__main__":
    main()
