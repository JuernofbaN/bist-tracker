import pandas as pd
import ta


# Ham OHLCV verisinden tüm teknik göstergeleri hesaplar; en son mum çubuğunun değerlerini döndürür
def calculate_indicators(df: pd.DataFrame) -> dict:
    # SMA50 için en az 50 bar gerekiyor
    if df is None or len(df) < 50:
        return {}

    df = df.copy()
    close = df["close"]
    high = df["high"]
    low = df["low"]

    # Series'in son değerini float'a çevirir; NaN veya hata varsa None döner
    def safe(series):
        try:
            v = float(series.iloc[-1])
            return round(v, 4) if not pd.isna(v) else None
        except Exception:
            return None

    # RSI: 30 altı aşırı satım, 70 üstü aşırı alım bölgesi
    rsi = safe(ta.momentum.RSIIndicator(close, window=14).rsi())

    # MACD: sinyal çizgisini yukarı kesen → alım, aşağı kesen → satım sinyali
    macd_ind = ta.trend.MACD(close, window_fast=12, window_slow=26, window_sign=9)
    macd = safe(macd_ind.macd())
    macd_signal = safe(macd_ind.macd_signal())
    macd_hist = safe(macd_ind.macd_diff())   # histogram: MACD - sinyal

    # Bollinger Bands: fiyatın bantlara göre konumu aşırı satım/alım tespitinde kullanılır
    bb = ta.volatility.BollingerBands(close, window=20, window_dev=2)
    bb_upper = safe(bb.bollinger_hband())
    bb_lower = safe(bb.bollinger_lband())
    bb_mid = safe(bb.bollinger_mavg())       # orta bant = 20 günlük SMA

    # Hareketli ortalamalar: kısa/uzun kesişimi trend dönüşümünü gösterir
    sma20 = safe(ta.trend.SMAIndicator(close, window=20).sma_indicator())
    sma50 = safe(ta.trend.SMAIndicator(close, window=50).sma_indicator())

    last_close = round(float(close.iloc[-1]), 2)

    # bb_pct: 0 = alt bantta, 1 = üst bantta; sinyal skorunda kullanılır
    bb_pct = None
    if bb_upper and bb_lower and bb_upper != bb_lower:
        bb_pct = round((last_close - bb_lower) / (bb_upper - bb_lower), 4)

    return {
        "rsi": rsi,
        "macd": macd,
        "macd_signal": macd_signal,
        "macd_hist": macd_hist,
        "bb_upper": bb_upper,
        "bb_lower": bb_lower,
        "bb_mid": bb_mid,
        "bb_pct": bb_pct,
        "sma20": sma20,
        "sma50": sma50,
        "close": last_close,
    }
