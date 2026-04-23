import pandas as pd
import numpy as np


# ── Returns ──────────────────────────────────────────────────────────────────

def daily_returns(df: pd.DataFrame) -> pd.Series:
    return df["Close"].pct_change()


def cumulative_returns(df: pd.DataFrame) -> pd.Series:
    dr = daily_returns(df).fillna(0)
    return (1 + dr).cumprod() - 1


# ── Moving Averages ───────────────────────────────────────────────────────────

def moving_average(df: pd.DataFrame, window: int) -> pd.Series:
    return df["Close"].rolling(window).mean()


# ── Bollinger Bands ──────────────────────────────────────────────────────────

def bollinger_bands(df: pd.DataFrame, window: int = 20, num_std: float = 2.0):
    """Returns (middle, upper, lower) as pd.Series."""
    mid = df["Close"].rolling(window).mean()
    std = df["Close"].rolling(window).std()
    return mid, mid + num_std * std, mid - num_std * std


# ── RSI ───────────────────────────────────────────────────────────────────────

def rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    delta = df["Close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


# ── Volatility ────────────────────────────────────────────────────────────────

def annualized_volatility(df: pd.DataFrame, trading_days: int = 252) -> float:
    dr = daily_returns(df).dropna()
    return float(dr.std() * np.sqrt(trading_days) * 100)


# ── Max Drawdown ─────────────────────────────────────────────────────────────

def max_drawdown(df: pd.DataFrame) -> float:
    close = df["Close"]
    roll_max = close.cummax()
    drawdown = (close - roll_max) / roll_max
    return float(drawdown.min() * 100)


# ── Summary Stats ─────────────────────────────────────────────────────────────

def summary_stats(df: pd.DataFrame) -> dict:
    if df.empty:
        return {}
    ytd_return = cumulative_returns(df).iloc[-1] * 100
    return {
        "Retorno YTD (%)":           round(ytd_return, 2),
        "Drawdown Máximo (%)":       round(max_drawdown(df), 2),
        "Volatilidade Anualizada (%)": round(annualized_volatility(df), 2),
        "Volume Médio Diário":       int(df["Volume"].mean()),
        "Máxima 2026 (R$)":          round(float(df["Close"].max()), 2),
        "Mínima 2026 (R$)":          round(float(df["Close"].min()), 2),
    }


# ── Correlation ───────────────────────────────────────────────────────────────

def correlation_matrix(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Correlation of daily returns across tickers."""
    returns = {}
    for ticker, df in data.items():
        if not df.empty:
            returns[ticker] = daily_returns(df)
    return pd.DataFrame(returns).corr()


# ── Local test ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import yfinance as yf
    from config import TICKERS, START_DATE, END_DATE

    for name, ticker in TICKERS.items():
        t = yf.Ticker(ticker)
        df = t.history(start=START_DATE, end=END_DATE, interval="1d")
        if df.empty:
            print(f"{ticker}: NO DATA")
            continue
        df.index = pd.to_datetime(df.index).tz_localize(None)
        stats = summary_stats(df)
        print(f"\n=== {name} ({ticker}) ===")
        for k, v in stats.items():
            print(f"  {k}: {v}")
