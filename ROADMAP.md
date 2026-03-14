# BIST 100 Takip & Al/Sat Tavsiye Sistemi — Roadmap

## Tech Stack
| Katman | Teknoloji |
|---|---|
| Backend | Python + FastAPI |
| Frontend | React + Tailwind (dark theme) |
| Veri | yfinance (BIST 100, 15dk gecikme) |
| Teknik Analiz | pandas-ta (RSI, MACD, Bollinger Bands, MA) |
| ML | XGBoost (pre-trained, retrain butonu) |
| AI/Haber | Ollama + Qwen2.5 7B |
| Grafik | TradingView Lightweight Charts |
| Haber Kaynakları | KAP (kap.org.tr) + RSS (BloombergHT, Dünya, Para, Mynet Finans, Ekonomim) |
| Veritabanı | Yok (her şey API'den anlık çekilir) |

## Sinyal Sistemi
- 5 seviye: **Kesin Al / Al / Nötr / Sat / Kesin Sat**
- Ağırlıklar: Teknik Analiz %40 + ML %40 + Haber AI %20

---

## Faz 1 — Temel Backend + Veri
- [x] Proje klasör yapısı oluştur
- [x] Python sanal ortam (venv) kur
- [x] FastAPI + bağımlılıkları yükle (`yfinance`, `pandas-ta`, `fastapi`, `uvicorn`)
- [x] BIST 100 hisse listesi tanımla
- [x] yfinance ile fiyat/hacim verisi çekme modülü
- [x] `pandas-ta` ile teknik göstergeler: RSI, MACD, Bollinger Bands, 20MA, 50MA
- [x] Kural tabanlı ham sinyal skoru (ML gelene kadar placeholder)
- [x] `/api/stocks` GET endpoint

## Faz 2 — Frontend (Ana Tablo)
- [x] Node.js kur
- [x] React + Tailwind dark theme projesi oluştur (Vite)
- [x] Ana tablo bileşeni: Hisse / Fiyat / Değişim% / Hacim / RSI / MACD / Sinyal / Haber Skoru / Genel Sinyal
- [x] Renk kodlaması: Yeşil (Al), Kırmızı (Sat), Gri (Nötr)
- [x] Yenile butonu
- [x] Loading skeleton ve hata yönetimi
- [x] Backend ile bağlantı (fetch /api/stocks)

## Faz 3 — ML Entegrasyonu
- [x] Feature engineering: teknik göstergeler → XGBoost girdisi
- [x] XGBoost model eğitim scripti (yfinance 3 yıllık geçmiş veri)
- [x] Model kaydet/yükle (`model/xgboost.pkl`)
- [x] ML sinyalini `/api/stocks` endpoint'ine ekle
- [x] UI'a "Modeli Yeniden Eğit" butonu + progress göstergesi

## Faz 4 — Haber & AI Analizi
- [x] KAP scraper (hisse bazlı, son 7 gün)
- [x] RSS feed toplayıcı (BloombergHT, Dünya, Para, Mynet, Ekonomim)
- [x] Ollama + Qwen2.5 7B entegrasyonu
- [x] Haber analizi prompt mühendisliği (Türkçe, hisse bazlı Al/Sat/Nötr skoru)
- [x] `/api/stocks/{ticker}/news` endpoint
- [x] Hisse detay paneli (tıklayınca açılır):
  - [x] TradingView Lightweight Charts fiyat grafiği (mum)
  - [x] KAP + RSS haberleri listesi
  - [x] Haber skoru + AI gerekçesi

## Faz 5 — Sinyal Birleştirme & Cila
- [x] Teknik skor + ML skoru + Haber skoru → ağırlıklı ortalama
- [x] 5'li final sinyal: Kesin Al / Al / Nötr / Sat / Kesin Sat
- [x] UI polish ve final testler

---

## Klasör Yapısı
```
bist-tracker/
├── ROADMAP.md
├── start.bat               ← tek tıkla başlat
├── backend/
│   ├── main.py             ← FastAPI app + tüm endpoint'ler
│   ├── data/
│   │   └── fetcher.py      ← yfinance OHLCV + fiyat çekici
│   ├── analysis/
│   │   ├── indicators.py   ← RSI, MACD, BB, SMA hesapları
│   │   ├── ml_model.py     ← XGBoost feature eng. + tahmin
│   │   └── signal.py       ← ağırlıklı sinyal birleştirici
│   ├── news/
│   │   ├── kap_scraper.py  ← KAP resmi bildirimler
│   │   ├── rss_scraper.py  ← 5 RSS kaynağı
│   │   └── ai_analyzer.py  ← Ollama/Qwen2.5 + keyword fallback
│   └── model/
│       ├── train.py        ← XGBoost eğitim scripti
│       └── xgboost.pkl     ← eğitim sonrası oluşur
└── frontend/
    └── src/
        ├── components/
        │   ├── StockTable.jsx   ← ana liste, sıralama, arama
        │   ├── StockDetail.jsx  ← grafik / teknik / haber sekmeleri
        │   ├── Chart.jsx        ← TradingView mum grafik
        │   ├── Header.jsx       ← ML model butonu
        │   └── SignalBadge.jsx  ← 5 seviye sinyal rozeti
        ├── hooks/
        │   └── useStocks.js
        └── App.jsx
```
