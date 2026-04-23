"""
Chart functions — each returns a go.Figure, no st.* calls here.
"""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from config import TICKER_COLORS
from analysis import (
    cumulative_returns,
    moving_average,
    bollinger_bands,
    rsi,
    daily_returns,
    correlation_matrix,
)

# ── Shared helpers ────────────────────────────────────────────────────────────

_PERIOD_DAYS = {"1M": 21, "3M": 63, "YTD": None}

def _trim(df: pd.DataFrame, period: str) -> pd.DataFrame:
    if period == "YTD" or period not in _PERIOD_DAYS:
        return df
    days = _PERIOD_DAYS[period]
    return df.iloc[-days:] if len(df) >= days else df


# ── Chart 1: Closing Price History ───────────────────────────────────────────

def chart_price_history(data: dict[str, pd.DataFrame], period: str = "YTD") -> go.Figure:
    fig = go.Figure()
    for ticker, df in data.items():
        if df.empty:
            continue
        d = _trim(df, period)
        fig.add_trace(go.Scatter(
            x=d.index, y=d["Close"],
            name=ticker,
            line=dict(color=TICKER_COLORS.get(ticker), width=2),
            hovertemplate="%{x|%d/%m/%Y}<br>R$ %{y:.2f}<extra>" + ticker + "</extra>",
        ))
    fig.update_layout(
        title="Histórico de Preço de Fechamento",
        xaxis_title="Data", yaxis_title="Preço (R$)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
    )
    return fig


# ── Chart 2: Cumulative Return ────────────────────────────────────────────────

def chart_cumulative_return(data: dict[str, pd.DataFrame], period: str = "YTD") -> go.Figure:
    fig = go.Figure()
    for ticker, df in data.items():
        if df.empty:
            continue
        d = _trim(df, period)
        cum_ret = cumulative_returns(d) * 100
        fig.add_trace(go.Scatter(
            x=cum_ret.index, y=cum_ret,
            name=ticker,
            line=dict(color=TICKER_COLORS.get(ticker), width=2),
            hovertemplate="%{x|%d/%m/%Y}<br>%{y:.2f}%<extra>" + ticker + "</extra>",
        ))
    fig.add_hline(y=0, line_dash="dash", line_color="gray", line_width=1)
    fig.update_layout(
        title="Retorno Acumulado % desde 01/jan/2026",
        xaxis_title="Data", yaxis_title="Retorno (%)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
    )
    return fig


# ── Chart 3: Candlestick + MA20 + MA50 ───────────────────────────────────────

def chart_candlestick(df: pd.DataFrame, ticker: str) -> go.Figure:
    ma20 = moving_average(df, 20)
    ma50 = moving_average(df, 50)

    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"],
        name="OHLC", increasing_line_color="#26a69a", decreasing_line_color="#ef5350",
    ))
    fig.add_trace(go.Scatter(
        x=ma20.index, y=ma20, name="MA20",
        line=dict(color="orange", width=1.5),
    ))
    fig.add_trace(go.Scatter(
        x=ma50.index, y=ma50, name="MA50",
        line=dict(color="purple", width=1.5),
    ))
    fig.update_layout(
        title=f"Candlestick + MA20/MA50 — {ticker}",
        xaxis_title="Data", yaxis_title="Preço (R$)",
        xaxis_rangeslider_visible=False,
    )
    return fig


# ── Chart 4: Volume Bars ──────────────────────────────────────────────────────

def chart_volume(df: pd.DataFrame, ticker: str) -> go.Figure:
    colors = [
        "#26a69a" if df["Close"].iloc[i] >= df["Open"].iloc[i] else "#ef5350"
        for i in range(len(df))
    ]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df.index, y=df["Volume"],
        marker_color=colors, name="Volume",
        hovertemplate="%{x|%d/%m/%Y}<br>%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        title=f"Volume Diário — {ticker}",
        xaxis_title="Data", yaxis_title="Volume",
    )
    return fig


# ── Chart 5: Bollinger Bands ──────────────────────────────────────────────────

def chart_bollinger(df: pd.DataFrame, ticker: str) -> go.Figure:
    mid, upper, lower = bollinger_bands(df)
    color = TICKER_COLORS.get(ticker, "#636efa")

    fig = go.Figure()
    # Shaded band
    fig.add_trace(go.Scatter(
        x=pd.concat([upper.dropna(), lower.dropna().iloc[::-1]]).index,
        y=pd.concat([upper.dropna(), lower.dropna().iloc[::-1]]),
        fill="toself", fillcolor="rgba(99,110,250,0.15)",
        line=dict(color="rgba(255,255,255,0)"),
        name="Banda", showlegend=True,
    ))
    fig.add_trace(go.Scatter(
        x=upper.index, y=upper, name="Superior",
        line=dict(color="rgba(99,110,250,0.6)", width=1, dash="dot"),
    ))
    fig.add_trace(go.Scatter(
        x=lower.index, y=lower, name="Inferior",
        line=dict(color="rgba(99,110,250,0.6)", width=1, dash="dot"),
    ))
    fig.add_trace(go.Scatter(
        x=mid.index, y=mid, name="MA20",
        line=dict(color="gray", width=1, dash="dash"),
    ))
    fig.add_trace(go.Scatter(
        x=df.index, y=df["Close"], name="Fechamento",
        line=dict(color=color, width=2),
    ))
    fig.update_layout(
        title=f"Bandas de Bollinger — {ticker}",
        xaxis_title="Data", yaxis_title="Preço (R$)",
    )
    return fig


# ── Chart 6: RSI ─────────────────────────────────────────────────────────────

def chart_rsi(df: pd.DataFrame, ticker: str) -> go.Figure:
    r = rsi(df).dropna()
    color = TICKER_COLORS.get(ticker, "#636efa")

    fig = go.Figure()
    fig.add_hrect(y0=70, y1=100, fillcolor="red", opacity=0.08, line_width=0, annotation_text="Overbought")
    fig.add_hrect(y0=0,  y1=30,  fillcolor="green", opacity=0.08, line_width=0, annotation_text="Oversold")
    fig.add_hline(y=70, line_dash="dash", line_color="red",   line_width=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", line_width=1)
    fig.add_trace(go.Scatter(
        x=r.index, y=r, name="RSI-14",
        line=dict(color=color, width=2),
        hovertemplate="%{x|%d/%m/%Y}<br>RSI: %{y:.1f}<extra></extra>",
    ))
    fig.update_layout(
        title=f"RSI-14 — {ticker}",
        xaxis_title="Data", yaxis_title="RSI",
        yaxis=dict(range=[0, 100]),
    )
    return fig


# ── Chart 7: Correlation Heatmap ──────────────────────────────────────────────

def chart_correlation(data: dict[str, pd.DataFrame]) -> go.Figure:
    corr = correlation_matrix(data)
    fig = go.Figure(go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.index.tolist(),
        colorscale="RdBu", zmin=-1, zmax=1,
        text=corr.round(2).values.astype(str),
        texttemplate="%{text}",
        hovertemplate="X: %{x}<br>Y: %{y}<br>Correlação: %{z:.3f}<extra></extra>",
    ))
    fig.update_layout(title="Heatmap de Correlação — Retornos Diários")
    return fig


# ── Chart 8: Return Distribution Histogram ────────────────────────────────────

def chart_return_histogram(data: dict[str, pd.DataFrame]) -> go.Figure:
    fig = go.Figure()
    for ticker, df in data.items():
        if df.empty:
            continue
        dr = daily_returns(df).dropna() * 100
        fig.add_trace(go.Histogram(
            x=dr, name=ticker,
            opacity=0.65,
            marker_color=TICKER_COLORS.get(ticker),
            nbinsx=40,
            hovertemplate="Retorno: %{x:.2f}%<br>Frequência: %{y}<extra>" + ticker + "</extra>",
        ))
    fig.update_layout(
        barmode="overlay",
        title="Distribuição de Retornos Diários",
        xaxis_title="Retorno Diário (%)", yaxis_title="Frequência",
    )
    return fig
