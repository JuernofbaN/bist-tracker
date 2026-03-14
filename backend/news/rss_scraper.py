"""
RSS haber toplayıcı.
Google News RSS ile hisse bazlı Türkçe haber arar.
Genel piyasa haberleri için BloombergHT / Dünya / Ekonomim feed'lerini kullanır.
"""

import feedparser
import urllib.parse
from datetime import datetime, timezone

# Genel piyasa haberleri için Türk finans kaynakları
MARKET_FEEDS = {
    "BloombergHT": "https://www.bloomberght.com/rss",
    "Dünya":       "https://www.dunya.com/rss",
    "Ekonomim":    "https://www.ekonomim.com/rss",
}

# Ticker → Google News'te aranacak arama terimi
# Her hisse için ticker + şirket adı kombinasyonu en iyi sonucu verir
TICKER_QUERY: dict[str, str] = {
    "THYAO":  "THYAO OR \"Türk Hava Yolları\" borsa",
    "GARAN":  "GARAN OR \"Garanti BBVA\" borsa hisse",
    "AKBNK":  "AKBNK OR Akbank borsa hisse",
    "ISCTR":  "ISCTR OR \"İş Bankası\" borsa hisse",
    "YKBNK":  "YKBNK OR \"Yapı Kredi\" borsa hisse",
    "HALKB":  "HALKB OR Halkbank borsa hisse",
    "VAKBN":  "VAKBN OR Vakıfbank borsa hisse",
    "BIMAS":  "BIMAS OR BIM borsa hisse",
    "MGROS":  "MGROS OR Migros borsa hisse",
    "TCELL":  "TCELL OR Turkcell borsa hisse",
    "TTKOM":  "TTKOM OR \"Türk Telekom\" borsa hisse",
    "ASELS":  "ASELS OR Aselsan borsa hisse",
    "FROTO":  "FROTO OR \"Ford Otosan\" borsa hisse",
    "TOASO":  "TOASO OR Tofaş borsa hisse",
    "ARCLK":  "ARCLK OR Arçelik borsa hisse",
    "VESTL":  "VESTL OR Vestel borsa hisse",
    "EREGL":  "EREGL OR Erdemir borsa hisse",
    "PETKM":  "PETKM OR Petkim borsa hisse",
    "TUPRS":  "TUPRS OR Tüpraş borsa hisse",
    "KCHOL":  "KCHOL OR \"Koç Holding\" borsa hisse",
    "SAHOL":  "SAHOL OR \"Sabancı Holding\" borsa hisse",
    "SISE":   "SISE OR Şişecam borsa hisse",
    "TAVHL":  "TAVHL OR \"TAV Havalimanları\" borsa hisse",
    "PGSUS":  "PGSUS OR Pegasus borsa hisse",
    "ULKER":  "ULKER OR Ülker borsa hisse",
    "EKGYO":  "EKGYO OR \"Emlak Konut\" borsa hisse",
    "ENKAI":  "ENKAI OR \"Enka İnşaat\" borsa hisse",
    "SASA":   "SASA OR \"Sasa Polyester\" borsa hisse",
    "GUBRF":  "GUBRF OR \"Gübre Fabrikaları\" borsa hisse",
    "LOGO":   "LOGO OR \"Logo Yazılım\" borsa hisse",
    "MAVI":   "MAVI OR \"Mavi Giyim\" borsa hisse",
    "SOKM":   "SOKM OR \"Şok Market\" borsa hisse",
    "DOHOL":  "DOHOL OR \"Doğan Holding\" borsa hisse",
    "CCOLA":  "CCOLA OR \"Coca Cola İçecek\" borsa hisse",
    "TKFEN":  "TKFEN OR Tekfen borsa hisse",
    "SKBNK":  "SKBNK OR Şekerbank borsa hisse",
}


# "Haber başlığı - Site Adı" formatından kaynak ve başlığı ayırır
def _split_source(raw_title: str, fallback: str) -> tuple[str, str]:
    if " - " in raw_title:
        parts = raw_title.rsplit(" - ", 1)
        return parts[1].strip(), parts[0].strip()
    return fallback, raw_title


# Tek bir RSS URL'sinden haberleri çeker
def _fetch_feed(name: str, url: str, max_items: int = 30) -> list[dict]:
    try:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:max_items]:
            published = entry.get("published_parsed") or entry.get("updated_parsed")
            pub_dt = datetime(*published[:6], tzinfo=timezone.utc) if published else None
            raw_title = entry.get("title", "")
            source, title = _split_source(raw_title, name)
            items.append({
                "source":    source,
                "title":     title,
                "summary":   entry.get("summary", ""),
                "link":      entry.get("link", ""),
                "published": pub_dt.isoformat() if pub_dt else None,
            })
        return items
    except Exception:
        return []


# Google News RSS ile hisse bazlı haber arar; çok daha isabetli sonuç verir
def fetch_news_for_ticker(ticker: str, max_total: int = 10) -> list[dict]:
    symbol = ticker.replace(".IS", "").upper()
    # Özel sorgu varsa kullan, yoksa sadece sembolü ara
    query  = TICKER_QUERY.get(symbol, f"{symbol} borsa hisse")
    encoded = urllib.parse.quote(query)
    url    = f"https://news.google.com/rss/search?q={encoded}&hl=tr&gl=TR&ceid=TR:tr"
    return _fetch_feed("Google News", url, max_items=max_total)


# Hisse filtresi olmadan genel piyasa haberlerini döner
def fetch_market_news(max_total: int = 20) -> list[dict]:
    all_news = []
    for name, url in MARKET_FEEDS.items():
        all_news.extend(_fetch_feed(name, url, max_items=7))
    return all_news[:max_total]
