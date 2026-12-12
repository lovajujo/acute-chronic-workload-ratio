"""Streamlit app: EWMA acute:chronic workload ratio from heart rate.

Reads data/daily_load.csv (made by build_daily_load.py) and computes the EWMA
with the same logic as acwr_ewma.ipynb. Run: streamlit run app.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="ACWR from heart rate", layout="wide")


@st.cache_data
def load_daily(path="data/daily_load.csv"):
    return pd.read_csv(path, parse_dates=["date"]).set_index("date")


def add_ewma(df):
    """Excluded days are removed before the EWMA and added back as empty values."""
    df = df.copy()
    valid = df.loc[df["excluded"] == 0, "hr_exertion"]
    df["ewma7"] = valid.ewm(alpha=2 / (7 + 1), adjust=False).mean().reindex(df.index)
    df["ewma28"] = valid.ewm(alpha=2 / (28 + 1), adjust=False).mean().reindex(df.index)
    df["acwr"] = df["ewma7"] / df["ewma28"]
    return df


def make_chart(df):
    start, end = pd.Timestamp("2025-04-01"), pd.Timestamp("2026-04-30")
    m = df.loc[start:end]
    half_day = pd.Timedelta(hours=12)

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.6, 0.4])
    fig.add_trace(go.Bar(x=m.index, y=m["hr_exertion"], name="daily load", marker_color="#9db4d6"), row=1, col=1)
    fig.add_trace(go.Scatter(x=m.index, y=m["ewma7"], name="EWMA7 (acute)", line=dict(color="#d62728")), row=1, col=1)
    fig.add_trace(go.Scatter(x=m.index, y=m["ewma28"], name="EWMA28 (chronic)", line=dict(color="#1f3b73")), row=1, col=1)
    fig.add_trace(go.Scatter(x=m.index, y=m["acwr"], name="ACWR", line=dict(color="black")), row=2, col=1)

    # 0.8-1.3 reference band (context only)
    fig.add_hrect(y0=0.8, y1=1.3, fillcolor="green", opacity=0.12, line_width=0, row=2, col=1)

    # excluded days (red) and the baseline period (grey), shaded in both rows
    for row in (1, 2):
        for d in m.index[m["excluded"] == 1]:
            fig.add_vrect(x0=d - half_day, x1=d + half_day, fillcolor="red", opacity=0.3, line_width=0, row=row, col=1)
        fig.add_vrect(x0=start - half_day, x1=pd.Timestamp("2025-04-15") + half_day, fillcolor="grey",
                      opacity=0.25, line_width=0, row=row, col=1)

    # legend entries for the shaded areas
    for name, color in [("excluded day", "rgba(255,0,0,0.3)"),
                        ("Building the baseline (data starts 19 Mar 2025)", "rgba(128,128,128,0.4)")]:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name,
                                 marker=dict(symbol="square", size=14, color=color)), row=1, col=1)

    fig.update_xaxes(range=[start - half_day, end + half_day])
    fig.update_yaxes(title_text="HR exertion", row=1, col=1)
    fig.update_yaxes(title_text="ACWR", rangemode="tozero", row=2, col=1)
    fig.update_layout(template="plotly", height=650, hovermode="x unified", legend=dict(orientation="h", y=-0.1),
                      margin=dict(t=40, l=60, r=20, b=40))
    return fig


df = add_ewma(load_daily())

st.title("Acute:chronic workload ratio from heart rate")
st.write("My daily training load from heart rate (Garmin watch and Polar Team Pro: football trainings, runs, rides, gym sessions), "
         "shown as acute:chronic workload ratio from April 2025 to April 2026.")

st.plotly_chart(make_chart(df), width="stretch", theme=None)  # theme=None: same look as the notebook
st.caption("Red: excluded days (heart rate measurement error). "
           "Grey: Building the baseline (data starts 19 Mar 2025).")

st.subheader("Heart-rate bands (HRmax 195 bpm)")
st.dataframe(pd.DataFrame({
    "Band": [1, 2, 3, 4, 5, 6, 7],
    "% of HRmax": ["25-45", "45-55", "55-65", "65-75", "75-85", "85-95", "95-105"],
    "Weight": ["x1", "x1", "x1.2", "x1.5", "x2.2", "x4.5", "x9"],
}), width='content', hide_index=True)

st.subheader("The ACWR model")
st.markdown("""
Each day's load is the minutes spent in each heart-rate band times the band's weight, added up over that day's sessions.

An **exponentially weighted moving average (EWMA)** gives recent days more weight than older days:

$$EWMA_t = \\alpha \\cdot load_t + (1-\\alpha) \\cdot EWMA_{t-1}, \\qquad \\alpha = \\frac{2}{N+1}$$

- **Acute load:** N = 7 days, so it follows the last week closely.
- **Chronic load:** N = 28 days, so it changes slowly and shows what I am used to.
- **ACWR = EWMA7 / EWMA28.** Around 1 means this week looks like my usual load; well above 1 means a sudden increase.

**Excluded days:** if heart rate covered less than 80% of a session, that day's load is unknown. Such days are taken
out of the series before the EWMA is calculated, so they do not change it, and no value is shown on them. They are
not treated as rest days.
""")
