# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the App

```bash
streamlit run app.py
# Opens at http://localhost:8501
```

## Testing Modules Independently

```bash
# Validate that all 3 tickers return data and print summary stats
python analysis.py

# Verify chart module imports cleanly
python -c "import charts; print('OK')"
```

## Installing Dependencies

```bash
pip install -r requirements.txt
# Or minimally:
pip install streamlit yfinance plotly pandas numpy
```

## Architecture

The data pipeline is strictly layered — each module depends only on modules below it:

```
config.py          ← tickers, date range, brand colors (no deps)
data_fetcher.py    ← yfinance fetch + @st.cache_data(ttl=3600)
analysis.py        ← pure pandas/numpy calculations (no Streamlit, no charts)
charts.py          ← returns go.Figure objects (no st.* calls — testable standalone)
app.py             ← Streamlit layout only; orchestrates all layers
```

**Key invariant:** `charts.py` contains zero Streamlit calls. All `st.*` usage lives exclusively in `app.py`. This keeps chart functions independently testable.

## config.py Is the Single Source of Truth

Adding a ticker, changing the date range, or changing brand colors must be done only in `config.py`. The rest of the codebase reads from it. `TICKERS` is an ordered dict `{display_name: ticker_symbol}` — insertion order controls display order throughout the UI.

## Data Fetching Rules

- Always use `yf.Ticker(ticker).history(...)` individually — not `yf.download()` multi-ticker (yfinance 1.x API difference).
- Strip timezone with `df.index = pd.to_datetime(df.index).tz_localize(None)` after fetch (required for clean Plotly x-axis).
- Always check `if df.empty` before processing — Yahoo Finance may return no data for a ticker.
- Cache TTL is 1 hour (`ttl=3600`). To force a fresh fetch during development, clear Streamlit's cache via the browser menu or restart the server.

## Period Filtering in Charts

`charts.py` uses `_trim(df, period)` to slice DataFrames. Period mapping: `"1M"` → last 21 trading days, `"3M"` → last 63, `"YTD"` → full dataset. The period selector in `app.py` is a single shared `st.radio` that feeds both Tab 1 charts.

## NaN Handling

RSI requires 14 bars and MA50 requires 50 bars before producing values. Always call `.dropna()` on these series before plotting to avoid rendering gaps at the start of the chart.
