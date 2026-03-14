import yfinance as yf
import pandas as pd
from typing import Optional

# BIST 100 hisse listesi (Yahoo Finance formatı: .IS uzantısı)
BIST100_TICKERS = [
    # --- Büyük Endeks Hisseleri (BIST 30 / BIST 100 çekirdeği) ---
    "AKBNK", "AKSEN", "ALARK", "ARCLK", "ASELS", "AYGAZ", "BIMAS", "BRSAN",
    "CCOLA", "CIMSA", "DOHOL", "ECILC", "ECZYT", "EGEEN", "EKGYO",
    "ENKAI", "EREGL", "FROTO", "GARAN", "GUBRF", "HALKB", "HEKTS", "ISCTR",
    "KARSN", "KCAER", "KCHOL", "KONYA", "KRDMD", "LOGO",
    "MAVI", "MGROS", "PETKM", "PGSUS", "SASA", "SISE",
    "SKBNK", "TAVHL", "TCELL", "THYAO", "TKFEN", "TMSN", "TOASO",
    "TTKOM", "TTRAK", "TUPRS", "ULKER", "VAKBN", "VESBE", "VESTL", "YKBNK",
    # --- Orta / Küçük Ölçekli ---
    "ZOREN", "AGESA", "ALBRK", "ANSGR", "ASUZU", "BAGFS", "BALAT",
    "BANVT", "BFREN", "BIOEN", "BNTAS", "BSOKE", "BTCIM", "BUCIM",
    "BURCE", "BURVA", "CANTE", "CEMTS", "CLEBI", "CMENT", "COSMO",
    "CUSAN", "DESA", "DEVA", "DOAS", "DYOBY",
    "EBEBK", "EDIP", "EMKEL", "EMNIS", "ENERY", "ENJSA", "EPLAS",
    "ETILR", "ETYAT", "EUPWR", "EUREN", "EYGYO", "FENER",
    "GESAN", "GLRYH", "GOLTS", "GSDHO", "GSRAY", "INDES", "ISGYO", "ISMEN",
    "KAREL", "KATMR", "KAYSE", "KMPUR", "KONTR", "KORDS", "KRPLS", "KUYAS",
    "LIDER", "LKMNH", "LUKSK", "MAALT", "MEDTR", "MEPET", "MMCAS", "MOBTL",
    "MPARK", "MTRKS", "NETAS", "NTHOL", "NUGYO", "NUHCM",
    "ODAS", "ONCSM", "ORGE", "OYAKC", "OYLUM", "OZGYO",
    "PAPIL", "PARSN", "PENGD", "PKENT", "PLTUR", "PNLSN", "POLHO",
    "PRKAB", "PRKME", "PRZMA", "RTALB", "RUBNS", "RYSAS",
    "SARKY", "SELVA", "SILVR", "SMRTG", "SNPAM", "SOKM", "SONME",
    "SUMAS", "SURGY", "SUWEN", "TATGD", "TBORG", "TDGYO", "TEKTU",
    "TEZOL", "TKNSA", "TLMAN", "TMPOL", "TRCAS", "TSPOR",
    "TUCLK", "TUKAS", "TUREX", "TURGG", "TURSG",
    "ULUUN", "ULUSE", "USAK", "USDTR", "VERUS", "VKING",
    "YAYLA", "YATAS", "YBTAS", "YEOTK", "YIGIT", "YUNSA", "ZRGYO",
]


# "THYAO" → "THYAO.IS" dönüşümü (Yahoo Finance Borsa İstanbul formatı)
def get_ticker_symbol(ticker: str) -> str:
    return f"{ticker}.IS"


# Geçmiş fiyat/hacim verisi çeker; gösterge hesabı için kullanılır (varsayılan: son 3 ay)
def fetch_stock_data(ticker: str, period: str = "3mo") -> Optional[pd.DataFrame]:
    symbol = get_ticker_symbol(ticker)
    try:
        df = yf.download(symbol, period=period, progress=False, auto_adjust=True)
        if df.empty:
            return None
        # yfinance yeni versiyonlarda MultiIndex döndürür, düzleştir
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0].lower() for c in df.columns]
        else:
            df.columns = [c.lower() for c in df.columns]
        return df
    except Exception:
        return None


# Anlık fiyat, bir önceki kapanış ve hacmi çeker; değişim% hesabında kullanılır
def fetch_current_price(ticker: str) -> Optional[dict]:
    symbol = get_ticker_symbol(ticker)
    try:
        t = yf.Ticker(symbol)
        info = t.fast_info
        return {
            "ticker": ticker,
            "price": round(info.last_price, 2) if info.last_price else None,
            "prev_close": round(info.previous_close, 2) if info.previous_close else None,
            "volume": int(info.last_volume) if info.last_volume else None,
        }
    except Exception:
        return None


# Toplu indirme; şu an kullanılmıyor (yfinance race condition nedeniyle sıralı tercih edildi)
def fetch_bulk_data(tickers: list[str], period: str = "3mo") -> dict[str, pd.DataFrame]:
    symbols = [get_ticker_symbol(t) for t in tickers]
    try:
        raw = yf.download(symbols, period=period, progress=False, auto_adjust=True, group_by="ticker")
        result = {}
        for ticker, symbol in zip(tickers, symbols):
            try:
                df = raw[symbol].dropna()
                if not df.empty:
                    df.columns = [c.lower() for c in df.columns]
                    result[ticker] = df
            except Exception:
                continue
        return result
    except Exception:
        return {}
