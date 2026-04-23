"""
Analisador de Ações Brasileiras 2026
Streamlit app — entry point
Run: streamlit run app.py
"""

import io
import streamlit as st
import pandas as pd

from config import TICKERS, TICKER_COLORS
from data_fetcher import fetch_all
from analysis import summary_stats, cumulative_returns
from charts import (
    chart_price_history,
    chart_cumulative_return,
    chart_candlestick,
    chart_volume,
    chart_bollinger,
    chart_rsi,
    chart_correlation,
    chart_return_histogram,
)

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Ações BR 2026",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Analisador de Ações Brasileiras 2026")
st.caption("Dados: Yahoo Finance · Cache: 1h · Atualizado até 23/04/2026")

# ── Load data ─────────────────────────────────────────────────────────────────

with st.spinner("Buscando dados do Yahoo Finance..."):
    data = fetch_all()

# Validate — stop early if all tickers failed
valid = {t: df for t, df in data.items() if not df.empty}
if not valid:
    st.error("Nenhum dado disponível. Verifique a conexão com o Yahoo Finance.")
    st.stop()

for ticker, df in data.items():
    if df.empty:
        st.warning(f"⚠️ Sem dados para {ticker}. Pulando este papel.")

# ── KPI metrics (top of page) ─────────────────────────────────────────────────

st.subheader("Desempenho no Ano")
kpi_cols = st.columns(len(TICKERS))
for col, (name, ticker) in zip(kpi_cols, TICKERS.items()):
    df = data.get(ticker, pd.DataFrame())
    if df.empty:
        col.metric(label=f"{name} ({ticker})", value="N/D")
        continue
    price_now  = df["Close"].iloc[-1]
    ytd_pct    = cumulative_returns(df).iloc[-1] * 100
    price_start = df["Close"].iloc[0]
    delta_str  = f"{ytd_pct:+.2f}% YTD"
    col.metric(
        label=f"{name} ({ticker})",
        value=f"R$ {price_now:.2f}",
        delta=delta_str,
        delta_color="normal",
    )

st.divider()

# ── Period selector (shared for Tabs 1 & 2) ───────────────────────────────────

period = st.radio(
    "Período",
    options=["1M", "3M", "YTD"],
    index=2,
    horizontal=True,
    key="period_global",
)

# ── Tabs ──────────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Visão Geral",
    "🔍 Análise por Ação",
    "📉 Estatísticas e Comparação",
    "📋 Dados Brutos",
])

# ──────────────────────────────────────────────────────────────────────────────
# Tab 1 — Overview
# ──────────────────────────────────────────────────────────────────────────────

with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(
            chart_price_history(valid, period=period),
            use_container_width=True,
        )
    with col_b:
        st.plotly_chart(
            chart_cumulative_return(valid, period=period),
            use_container_width=True,
        )

# ──────────────────────────────────────────────────────────────────────────────
# Tab 2 — Per-stock analysis
# ──────────────────────────────────────────────────────────────────────────────

with tab2:
    ticker_options = {name: t for name, t in TICKERS.items() if t in valid}
    if not ticker_options:
        st.error("Sem dados disponíveis para análise individual.")
    else:
        selected_name = st.selectbox("Escolha a ação", options=list(ticker_options.keys()))
        selected_ticker = ticker_options[selected_name]
        df_sel = valid[selected_ticker]

        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(
                chart_candlestick(df_sel, selected_ticker),
                use_container_width=True,
            )
        with col2:
            st.plotly_chart(
                chart_volume(df_sel, selected_ticker),
                use_container_width=True,
            )

        col3, col4 = st.columns(2)
        with col3:
            st.plotly_chart(
                chart_bollinger(df_sel, selected_ticker),
                use_container_width=True,
            )
        with col4:
            st.plotly_chart(
                chart_rsi(df_sel, selected_ticker),
                use_container_width=True,
            )

# ──────────────────────────────────────────────────────────────────────────────
# Tab 3 — Statistics & Comparison
# ──────────────────────────────────────────────────────────────────────────────

with tab3:
    # Summary table
    st.subheader("Tabela de Estatísticas Resumo")
    stats_rows = {}
    for ticker, df in valid.items():
        stats_rows[ticker] = summary_stats(df)

    if stats_rows:
        stats_df = pd.DataFrame(stats_rows).T
        # Format numeric columns
        fmt = {col: "{:,.2f}" for col in stats_df.select_dtypes("number").columns}
        st.dataframe(stats_df.style.format(fmt, na_rep="N/D"), use_container_width=True)

    col_h, col_hist = st.columns(2)
    with col_h:
        st.plotly_chart(chart_correlation(valid), use_container_width=True)
    with col_hist:
        st.plotly_chart(chart_return_histogram(valid), use_container_width=True)

# ──────────────────────────────────────────────────────────────────────────────
# Tab 4 — Raw Data + CSV Download
# ──────────────────────────────────────────────────────────────────────────────

with tab4:
    st.subheader("Dados OHLCV Completos")
    ticker_for_raw = st.selectbox(
        "Escolha a ação",
        options=[t for t in TICKERS.values() if t in valid],
        key="raw_ticker",
    )
    df_raw = valid[ticker_for_raw].copy()
    df_raw.index = df_raw.index.strftime("%Y-%m-%d")
    df_raw.index.name = "Data"

    st.dataframe(df_raw.style.format("{:,.2f}", subset=["Open", "High", "Low", "Close"]),
                 use_container_width=True)

    # CSV download
    csv_buffer = io.StringIO()
    df_raw.to_csv(csv_buffer)
    st.download_button(
        label=f"⬇️ Baixar {ticker_for_raw} como CSV",
        data=csv_buffer.getvalue().encode("utf-8"),
        file_name=f"{ticker_for_raw}_2026.csv",
        mime="text/csv",
    )
