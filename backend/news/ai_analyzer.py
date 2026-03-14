"""
Ollama + Qwen2.5 tabanlı haber sentiment analizi.
Haberleri Türkçe prompt ile analiz eder, -2..+2 arası sinyal skoru döner.
Ollama kurulu değilse veya model yoksa basit kelime tabanlı fallback kullanır.
"""

import re
import ollama

OLLAMA_MODEL = "qwen2.5:7b"

# Ollama'nın çalışır durumda olup olmadığını kontrol eder
def _ollama_available() -> bool:
    try:
        ollama.list()
        return True
    except Exception:
        return False


# Haber metinlerinden oluşan prompt'u Ollama'ya gönderir, skoru parse eder
def _analyze_with_llm(ticker: str, articles: list[dict]) -> dict:
    headlines = "\n".join(
        f"- [{a['source']}] {a['title']}" for a in articles[:8]
    )

    prompt = f"""Sen bir Türk borsası analisti asistanısın.
Aşağıdaki {ticker} hissesiyle ilgili haberleri oku ve değerlendir.

Haberler:
{headlines}

Görev:
1. Haberlerin {ticker} hissesi için genel etkisini değerlendir.
2. Aşağıdaki formatta JSON döndür (başka hiçbir şey yazma):

{{"score": <-2 ile +2 arası ondalıklı sayı>, "reason": "<tek cümle Türkçe gerekçe>", "signal": "<KESIN_AL|AL|NOTR|SAT|KESIN_SAT>"}}

Skor kılavuzu:
  +2.0: Çok olumlu (kar patlaması, anlaşma, yüksek temettü)
  +1.0: Olumlu (beklentilerin üstü sonuçlar, olumlu sektör haberi)
   0.0: Nötr veya karışık haberler
  -1.0: Olumsuz (zarar açıklama, dava, sektör baskısı)
  -2.0: Çok olumsuz (iflas, büyük skandal, ani yönetim krizi)"""

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.1},
        )
        text = response["message"]["content"].strip()

        # JSON bloğu varsa içini çıkar
        json_match = re.search(r'\{.*?\}', text, re.DOTALL)
        if json_match:
            import json
            data = json.loads(json_match.group())
            score = float(data.get("score", 0))
            score = max(-2.0, min(2.0, score))
            return {
                "score":  round(score, 3),
                "reason": data.get("reason", ""),
                "signal": data.get("signal", "NOTR"),
                "method": "ollama",
            }
    except Exception:
        pass

    return _keyword_fallback(articles)


# Ollama yoksa basit anahtar kelime sayımıyla skor üretir
POSITIVE_WORDS = [
    "kar", "büyüme", "artış", "rekor", "temettü", "anlaşma", "ihracat",
    "güçlü", "olumlu", "yükseliş", "başarı", "kazanç", "ihale", "sözleşme",
]
NEGATIVE_WORDS = [
    "zarar", "düşüş", "kayıp", "dava", "soruşturma", "kriz", "iflas",
    "borç", "olumsuz", "azalma", "endişe", "risk", "ceza", "istifa",
]

def _keyword_fallback(articles: list[dict]) -> dict:
    text = " ".join(
        (a["title"] + " " + a.get("summary", "")).lower() for a in articles
    )
    pos = sum(1 for w in POSITIVE_WORDS if w in text)
    neg = sum(1 for w in NEGATIVE_WORDS if w in text)
    raw = (pos - neg) / max(1, pos + neg)   # -1..+1
    score = round(raw * 2.0, 3)             # -2..+2
    return {
        "score":  score,
        "reason": f"{pos} olumlu / {neg} olumsuz kelime bulundu",
        "signal": "AL" if score > 0.5 else "SAT" if score < -0.5 else "NOTR",
        "method": "keyword",
    }


# Ana fonksiyon — haber listesini analiz eder, skor + gerekçe döner
def analyze_news(ticker: str, articles: list[dict]) -> dict:
    """
    articles: rss_scraper veya kap_scraper'dan gelen haber listesi
    Dönen dict: {"score": float, "reason": str, "signal": str, "method": str}
    """
    if not articles:
        return {"score": 0.0, "reason": "Haber bulunamadı", "signal": "NOTR", "method": "none"}

    if _ollama_available():
        return _analyze_with_llm(ticker, articles)
    else:
        return _keyword_fallback(articles)
