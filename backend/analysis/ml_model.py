"""
XGBoost tabanlı ML modeli.
Teknik göstergelerden feature vektörü çıkarır, eğitilmiş modelle sinyal skoru üretir.
"""

import os
import pickle
import numpy as np
import pandas as pd

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "model", "xgboost.pkl")

# --- Feature mühendisliği ---

# Ham OHLCV DataFrame'inden ML için özellik satırları üretir; her satır bir gün
def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    close = df["close"]
    high  = df["high"]
    low   = df["low"]
    vol   = df["volume"]

    import ta

    # RSI
    df["rsi"] = ta.momentum.RSIIndicator(close, window=14).rsi()

    # MACD göstergeleri
    macd_ind = ta.trend.MACD(close, window_fast=12, window_slow=26, window_sign=9)
    df["macd"]      = macd_ind.macd()
    df["macd_sig"]  = macd_ind.macd_signal()
    df["macd_hist"] = macd_ind.macd_diff()

    # Bollinger Bands — fiyatın bant içindeki konumu
    bb = ta.volatility.BollingerBands(close, window=20, window_dev=2)
    bb_up  = bb.bollinger_hband()
    bb_low = bb.bollinger_lband()
    df["bb_pct"] = (close - bb_low) / (bb_up - bb_low + 1e-9)

    # Hareketli ortalama oranları — fiyat ortalamanın ne kadar üstünde/altında?
    sma20 = ta.trend.SMAIndicator(close, window=20).sma_indicator()
    sma50 = ta.trend.SMAIndicator(close, window=50).sma_indicator()
    df["close_sma20"] = close / (sma20 + 1e-9) - 1
    df["close_sma50"] = close / (sma50 + 1e-9) - 1
    df["sma20_sma50"] = sma20 / (sma50 + 1e-9) - 1

    # N günlük fiyat değişim yüzdeleri — momentum özellikleri
    for n in [3, 5, 10, 20]:
        df[f"ret_{n}d"] = close.pct_change(n)

    # Hacim normalizasyonu — anlık hacim 20 günlük ortalamanın katı
    vol_ma20 = vol.rolling(20).mean()
    df["vol_ratio"] = vol / (vol_ma20 + 1e-9)

    # ATR: volatilite ölçüsü — büyük ATR = yüksek risk/fırsat
    df["atr"] = ta.volatility.AverageTrueRange(high, low, close, window=14).average_true_range()
    df["atr_pct"] = df["atr"] / (close + 1e-9)

    feature_cols = [
        "rsi", "macd", "macd_sig", "macd_hist",
        "bb_pct", "close_sma20", "close_sma50", "sma20_sma50",
        "ret_3d", "ret_5d", "ret_10d", "ret_20d",
        "vol_ratio", "atr_pct",
    ]

    return df[feature_cols].dropna()


# Eğitilmiş modeli diskten yükler; yoksa None döner
def load_model():
    if not os.path.exists(MODEL_PATH):
        return None
    with open(MODEL_PATH, "rb") as f:
        return pickle.load(f)


# Modeli diske kaydeder
def save_model(model):
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)


# Göstergelerden tek satır feature vektörü üretir — tahmin için kullanılır
def indicators_to_features(ind: dict) -> np.ndarray | None:
    """
    calculate_indicators() çıktısını ML modeline beslenebilir NumPy dizisine çevirir.
    Eksik gösterge varsa None döner.
    """
    keys = [
        "rsi", "macd", "macd_signal", "macd_hist",
        "bb_pct",
    ]
    # Basit kontrol — kritik göstergelerden biri yoksa tahmin yapılamaz
    if any(ind.get(k) is None for k in keys):
        return None

    close    = ind.get("close", 0)
    sma20    = ind.get("sma20") or close
    sma50    = ind.get("sma50") or close

    row = [
        ind["rsi"],
        ind["macd"],
        ind["macd_signal"],    # macd_sig
        ind["macd_hist"],
        ind["bb_pct"],
        close / (sma20 + 1e-9) - 1,   # close_sma20
        close / (sma50 + 1e-9) - 1,   # close_sma50
        sma20 / (sma50 + 1e-9) - 1,   # sma20_sma50
        0.0,  # ret_3d  — anlık tahmin için geçmiş değişim bilinmiyor, 0 kullan
        0.0,  # ret_5d
        0.0,  # ret_10d
        0.0,  # ret_20d
        1.0,  # vol_ratio — bilinmiyorsa nötr (1.0)
        0.01, # atr_pct  — bilinmiyorsa küçük değer
    ]

    return np.array(row, dtype=float).reshape(1, -1)


# Verilen göstergelerden ML sinyali üretir; -2..+2 aralığında float döner
def predict_ml_score(indicators: dict) -> float | None:
    model = load_model()
    if model is None:
        return None  # model henüz eğitilmedi

    features = indicators_to_features(indicators)
    if features is None:
        return None

    try:
        # XGBoost sınıflandırıcı: sınıf olasılıkları → skora dönüştür
        # Sınıflar: 0=Sat (-1), 1=Nötr (0), 2=Al (+1) şeklinde eğitildi
        proba = model.predict_proba(features)[0]  # [sat_prob, notr_prob, al_prob]
        # Beklenti: (-1)*sat + 0*notr + (+1)*al → -1..+1 → *2 → -2..+2
        score = float((-1.0 * proba[0]) + (0.0 * proba[1]) + (1.0 * proba[2]))
        score = score * 2.0
        return round(max(-2.0, min(2.0, score)), 3)
    except Exception:
        return None
