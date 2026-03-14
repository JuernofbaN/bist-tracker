from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import asyncio
from concurrent.futures import ThreadPoolExecutor

from data.fetcher import fetch_stock_data, fetch_current_price, BIST100_TICKERS
from analysis.indicators import calculate_indicators
from analysis.signal import build_signal
from analysis.ml_model import predict_ml_score, load_model, MODEL_PATH
from news.rss_scraper import fetch_news_for_ticker
from news.kap_scraper import fetch_kap_news
from news.ai_analyzer import analyze_news
import threading
import os

app = FastAPI(title="BIST Tracker API", version="1.0.0")

# Tüm originlere CORS izni ver (frontend geliştirme sürecinde gerekli)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

executor = ThreadPoolExecutor(max_workers=10)


# Tek bir hisse için veri çek → gösterge hesapla → sinyal üret, sonucu dict olarak döndür
def process_ticker(ticker: str) -> dict | None:
    try:
        df = fetch_stock_data(ticker, period="3mo")
        if df is None or df.empty:
            return None
    except Exception:
        return None

    try:
        price_info = fetch_current_price(ticker)
        indicators = calculate_indicators(df)
        ml_score   = predict_ml_score(indicators)
        signal     = build_signal(ticker, indicators, ml_score=ml_score)
    except Exception:
        return None

    close = indicators.get("close") or (price_info.get("price") if price_info else None)
    prev_close = price_info.get("prev_close") if price_info else None
    change_pct = None
    if close and prev_close and prev_close != 0:
        change_pct = round((close - prev_close) / prev_close * 100, 2)

    return {
        "ticker": ticker,
        "price": close,
        "change_pct": change_pct,
        "volume": price_info.get("volume") if price_info else None,
        "rsi": indicators.get("rsi"),
        "macd": indicators.get("macd"),
        "macd_signal": indicators.get("macd_signal"),
        "bb_pct": indicators.get("bb_pct"),
        "sma20": indicators.get("sma20"),
        "sma50": indicators.get("sma50"),
        "tech_score": signal["tech_score"],
        "ml_score": signal["ml_score"],
        "news_score": signal["news_score"],
        "final_score": signal["final_score"],
        "signal": signal["signal"],
    }


# Birden fazla hisseyi sırayla işle; ?limit=20&offset=0 ile sayfalama desteklenir
@app.get("/api/stocks")
async def get_stocks(
    tickers: str = Query(default=None, description="Virgülle ayrılmış hisse listesi, boşsa BIST100"),
    limit:  int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0,  ge=0),
):
    if tickers:
        target = [t.strip().upper() for t in tickers.split(",")]
        loop = asyncio.get_event_loop()
        results = [await loop.run_in_executor(None, process_ticker, t) for t in target]
    else:
        loop = asyncio.get_event_loop()
        results = []
        skipped = 0
        for t in BIST100_TICKERS:
            if len(results) >= limit:
                break
            r = await loop.run_in_executor(None, process_ticker, t)
            if r is None:
                continue
            # offset kadar geçerli hisseyi atla, sonrasını topla
            if skipped < offset:
                skipped += 1
                continue
            results.append(r)
        return {
            "count": len(results),
            "offset": offset,
            "total": len(BIST100_TICKERS),
            "data": results,
        }

    return {
        "count": len([r for r in results if r]),
        "offset": offset,
        "total": len(BIST100_TICKERS),
        "data": [r for r in results if r],
    }


# Tek hisse detayı; örn. GET /api/stocks/THYAO
@app.get("/api/stocks/{ticker}")
async def get_stock(ticker: str):
    ticker = ticker.upper()
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(executor, process_ticker, ticker)
    if result is None:
        raise HTTPException(status_code=404, detail=f"{ticker} için veri bulunamadı")
    return result


# Servis ayakta mı kontrolü
@app.get("/health")
async def health():
    return {"status": "ok"}


# ML modelinin eğitilmiş olup olmadığını ve model dosyasının boyutunu döner
@app.get("/api/ml/status")
async def ml_status():
    exists = os.path.exists(MODEL_PATH)
    size   = os.path.getsize(MODEL_PATH) if exists else 0
    return {
        "trained": exists,
        "model_size_kb": round(size / 1024, 1),
    }


# Eğitimi arka planda başlatır; uzun süreceği için non-blocking çalışır
_training_lock = threading.Lock()
_training_status = {"running": False, "done": False, "error": None}

@app.post("/api/ml/train")
async def train_model():
    if _training_status["running"]:
        return {"message": "Eğitim zaten devam ediyor", "status": _training_status}

    def _run_training():
        _training_status["running"] = True
        _training_status["done"]    = False
        _training_status["error"]   = None
        try:
            # train.py'deki main() fonksiyonunu doğrudan çağır
            import sys
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), "model"))
            from model.train import main as train_main
            train_main()
            _training_status["done"] = True
        except Exception as e:
            _training_status["error"] = str(e)
        finally:
            _training_status["running"] = False

    t = threading.Thread(target=_run_training, daemon=True)
    t.start()
    return {"message": "Eğitim başlatıldı", "status": _training_status}


# Eğitim sürecinin anlık durumunu döner
@app.get("/api/ml/train/status")
async def train_status():
    return _training_status


# Hisse haberlerini KAP + RSS'ten çekip AI ile analiz eder; detay panelinde kullanılır
@app.get("/api/stocks/{ticker}/news")
async def get_stock_news(ticker: str):
    ticker = ticker.upper()

    def _fetch():
        # KAP resmi bildirimleri + RSS haberleri birleştir
        kap     = fetch_kap_news(ticker)
        rss     = fetch_news_for_ticker(ticker)
        articles = kap + rss
        analysis = analyze_news(ticker, articles)
        return {"ticker": ticker, "articles": articles, "analysis": analysis}

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, _fetch)


# Mum grafik için OHLCV verisi; TradingView Lightweight Charts formatında döner
@app.get("/api/stocks/{ticker}/chart")
async def get_chart_data(
    ticker: str,
    period: str = Query(default="3mo", description="1mo / 3mo / 6mo / 1y / 2y"),
):
    ticker = ticker.upper()

    def _fetch():
        df = fetch_stock_data(ticker, period=period)
        if df is None or df.empty:
            return []
        candles = []
        for ts, row in df.iterrows():
            candles.append({
                "time":   ts.strftime("%Y-%m-%d"),
                "open":   round(float(row["open"]),  2),
                "high":   round(float(row["high"]),  2),
                "low":    round(float(row["low"]),   2),
                "close":  round(float(row["close"]), 2),
                "volume": int(row["volume"]),
            })
        return candles

    loop = asyncio.get_event_loop()
    data = await loop.run_in_executor(executor, _fetch)
    return {"ticker": ticker, "period": period, "candles": data}
