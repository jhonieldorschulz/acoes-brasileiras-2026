import streamlit as st
import yfinance as yf
import pandas as pd
from config import TICKERS, START_DATE, END_DATE


@st.cache_data(ttl=3600)
def fetch_ticker_data(ticker: str, start: str = START_DATE, end: str = END_DATE) -> pd.DataFrame:
    """Fetch OHLCV data for a single ticker from Yahoo Finance."""
    t = yf.Ticker(ticker)
    df = t.history(start=start, end=end, interval="1d")
    if df.empty:
        return pd.DataFrame()
    # Keep only standard OHLCV columns
    cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
    df = df[cols].copy()
    df.index = pd.to_datetime(df.index).tz_localize(None)
    return df


@st.cache_data(ttl=3600)
def fetch_all() -> dict[str, pd.DataFrame]:
    """Return {ticker: DataFrame} for all configured tickers."""
    result = {}
    for name, ticker in TICKERS.items():
        df = fetch_ticker_data(ticker)
        result[ticker] = df
    return result
