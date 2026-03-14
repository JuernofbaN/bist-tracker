"""
Kural tabanlı sinyal skoru.
Faz 3'te ML skoru da buraya entegre edilecek.

Skor aralığı: -2.0 (Kesin Sat) → +2.0 (Kesin Al)
"""

# Sayısal skoru etiket dizgesine çeviren eşik tablosu
SIGNAL_LABELS = {
    (1.0, 2.01):   "KESIN_AL",
    (0.3, 1.0):    "AL",
    (-0.3, 0.3):   "NOTR",
    (-1.0, -0.3):  "SAT",
    (-2.01, -1.0): "KESIN_SAT",
}


# Sayısal skoru SIGNAL_LABELS tablosundaki etiketle eşleştirir
def label_from_score(score: float) -> str:
    for (low, high), label in SIGNAL_LABELS.items():
        if low <= score < high:
            return label
    return "NOTR"


# Her göstergeye oy (-1..+1) verir, ortalamasını alır, -2..+2 aralığına ölçekler
def technical_score(indicators: dict) -> float:
    if not indicators:
        return 0.0

    votes = []

    # RSI oyu: 30 altı güçlü al, 70 üstü güçlü sat
    rsi = indicators.get("rsi")
    if rsi is not None:
        if rsi < 30:
            votes.append(1.0)
        elif rsi < 45:
            votes.append(0.5)
        elif rsi > 70:
            votes.append(-1.0)
        elif rsi > 55:
            votes.append(-0.5)
        else:
            votes.append(0.0)

    # MACD oyu: histogram yönüne göre ağırlık artar
    macd = indicators.get("macd")
    macd_signal = indicators.get("macd_signal")
    macd_hist = indicators.get("macd_hist")
    if macd is not None and macd_signal is not None:
        if macd > macd_signal:
            votes.append(0.8 if macd_hist and macd_hist > 0 else 0.4)
        else:
            votes.append(-0.8 if macd_hist and macd_hist < 0 else -0.4)

    # MA oyları: fiyat > SMA → yükseliş trendi; SMA20 > SMA50 → altın/ölüm kesişimi
    close = indicators.get("close")
    sma20 = indicators.get("sma20")
    sma50 = indicators.get("sma50")
    if close and sma20:
        votes.append(0.6 if close > sma20 else -0.6)
    if close and sma50:
        votes.append(0.6 if close > sma50 else -0.6)
    if sma20 and sma50:
        votes.append(0.5 if sma20 > sma50 else -0.5)

    # Bollinger oyu: alt banda yakın → oversold → al, üst banda yakın → overbought → sat
    bb_pct = indicators.get("bb_pct")
    if bb_pct is not None:
        if bb_pct < 0.1:
            votes.append(0.7)
        elif bb_pct > 0.9:
            votes.append(-0.7)
        else:
            votes.append(0.0)

    if not votes:
        return 0.0

    raw = sum(votes) / len(votes)   # -1..+1 normalize
    score = raw * 2.0               # -2..+2 ölçeğe getir
    return round(max(-2.0, min(2.0, score)), 3)


# Teknik, ML ve haber skorlarını ağırlıklı ortalamayla birleştirerek final sinyali üretir
def build_signal(ticker: str, indicators: dict, ml_score: float = None, news_score: float = None) -> dict:
    """
    Ağırlık dağılımı:
      - Teknik %40 + ML %40 + Haber %20  (üçü de varsa)
      - Teknik %67 + ML %33              (haber yoksa)
      - Teknik %80 + Haber %20           (ML yoksa)
      - Sadece Teknik                    (Faz 1 geçici hali)
    """
    tech = technical_score(indicators)

    if ml_score is not None and news_score is not None:
        final = tech * 0.40 + ml_score * 0.40 + news_score * 0.20
    elif ml_score is not None:
        final = tech * 0.67 + ml_score * 0.33
    elif news_score is not None:
        final = tech * 0.80 + news_score * 0.20
    else:
        final = tech

    final = round(max(-2.0, min(2.0, final)), 3)

    return {
        "ticker": ticker,
        "tech_score": tech,
        "ml_score": ml_score,
        "news_score": news_score,
        "final_score": final,
        "signal": label_from_score(final),
    }
