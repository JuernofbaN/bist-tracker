"""
KAP (Kamuyu Aydınlatma Platformu) haber toplayıcı.
kap.org.tr'nin JSON API'sini kullanarak hisse bazlı resmi bildirimleri çeker.
"""

import httpx
from datetime import datetime, timedelta, timezone

KAP_BASE = "https://www.kap.org.tr/tr/api"
HEADERS  = {"User-Agent": "Mozilla/5.0 (compatible; BIST-Tracker/1.0)"}


# KAP'ta şirket arama — ticker'dan şirket kodunu bulur
def _search_company(ticker: str) -> str | None:
    symbol = ticker.replace(".IS", "").upper()
    try:
        r = httpx.get(
            f"{KAP_BASE}/search",
            params={"query": symbol},
            headers=HEADERS,
            timeout=8,
        )
        data = r.json()
        # İlk eşleşen şirketi al
        companies = data.get("companies", [])
        for c in companies:
            if c.get("ticker", "").upper() == symbol:
                return c.get("memberCode") or c.get("code")
        return companies[0].get("memberCode") if companies else None
    except Exception:
        return None


# Şirket koduna göre son N günlük KAP bildirimlerini çeker
def _fetch_disclosures(member_code: str, days: int = 7) -> list[dict]:
    try:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        r = httpx.get(
            f"{KAP_BASE}/disclosures",
            params={"memberCode": member_code, "from": since},
            headers=HEADERS,
            timeout=10,
        )
        items = []
        for d in r.json():
            items.append({
                "source":    "KAP",
                "title":     d.get("disclosureType", "") + ": " + d.get("title", ""),
                "summary":   d.get("summary", ""),
                "link":      f"https://www.kap.org.tr/tr/Bildirim/{d.get('disclosureIndex','')}",
                "published": d.get("publishDate"),
            })
        return items
    except Exception:
        return []


# Verilen ticker için son 7 günlük KAP bildirimlerini döner
def fetch_kap_news(ticker: str, days: int = 7) -> list[dict]:
    code = _search_company(ticker)
    if not code:
        return []
    return _fetch_disclosures(code, days=days)
