import { useState, useEffect } from 'react'
import { useStockDetail } from '../hooks/useStocks'
import SignalBadge from './SignalBadge'
import Chart from './Chart'

const fmt = (v, d = 2) => v != null ? Number(v).toFixed(d) : '—'

// Tek bir gösterge kartı
function Metric({ label, value, sub }) {
  return (
    <div className="bg-slate-800/60 border border-slate-700 rounded-xl p-4">
      <p className="text-xs text-slate-400 mb-1">{label}</p>
      <p className="text-xl font-semibold text-slate-100">{value}</p>
      {sub && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
    </div>
  )
}

// Puan çubuğu — -2..+2 skoru 0–100% genişliğe çevirir
function ScoreBar({ label, value }) {
  const pct = Math.min(100, Math.max(0, ((value ?? 0) + 2) / 4 * 100))
  const color = pct >= 60 ? 'bg-emerald-500' : pct >= 40 ? 'bg-yellow-500' : 'bg-red-500'
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-400 mb-1">
        <span>{label}</span>
        <span>{value != null ? fmt(value) : '—'}</span>
      </div>
      <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

// AI analiz sonuç kartı — skor + gerekçe + yöntem
function NewsAnalysis({ analysis }) {
  if (!analysis) return null
  const score = analysis.score ?? 0
  const color = score > 0.3 ? 'text-emerald-400' : score < -0.3 ? 'text-red-400' : 'text-yellow-400'
  return (
    <div className="bg-slate-800/40 border border-slate-700 rounded-xl p-4 space-y-1">
      <div className="flex items-center gap-2">
        <span className="text-xs text-slate-400">AI Analizi</span>
        <span className={`text-sm font-semibold ${color}`}>{fmt(score)}</span>
        <SignalBadge signal={analysis.signal} />
        <span className="text-xs text-slate-500 ml-auto">{analysis.method}</span>
      </div>
      {analysis.reason && <p className="text-xs text-slate-300">{analysis.reason}</p>}
    </div>
  )
}

// Tek haber satırı — tıklanınca yeni sekmede açılır
function NewsItem({ article }) {
  return (
    <a href={article.link} target="_blank" rel="noopener noreferrer"
      className="block hover:bg-slate-800/40 rounded-lg p-3 transition-colors">
      <div className="flex items-center gap-2 mb-0.5">
        <span className="text-xs bg-slate-700 text-slate-300 px-1.5 py-0.5 rounded">{article.source}</span>
        {article.published && (
          <span className="text-xs text-slate-500">
            {new Date(article.published).toLocaleDateString('tr-TR')}
          </span>
        )}
      </div>
      <p className="text-sm text-slate-200 leading-snug">{article.title}</p>
    </a>
  )
}

// Haber paneli — /api/stocks/{ticker}/news endpoint'inden veri çeker
function NewsPanel({ ticker }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    fetch(`/api/stocks/${ticker}/news`)
      .then(r => r.json())
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false))
  }, [ticker])

  if (loading) return <p className="text-xs text-slate-500 animate-pulse py-4">Haberler yükleniyor…</p>

  const articles = data?.articles ?? []
  return (
    <div className="space-y-3">
      <NewsAnalysis analysis={data?.analysis} />
      {articles.length === 0
        ? <p className="text-xs text-slate-500 py-2">Bu hisse için haber bulunamadı.</p>
        : <div className="divide-y divide-slate-800">{articles.map((a, i) => <NewsItem key={i} article={a} />)}</div>
      }
    </div>
  )
}

// Seçili hisse için detay sayfası — Teknik Analiz ve Haberler & AI sekmeleri
export default function StockDetail({ ticker, onBack }) {
  const { data, loading, error } = useStockDetail(ticker)
  const [tab, setTab] = useState('grafik')

  if (loading) return (
    <div className="flex items-center justify-center h-64 text-slate-400">
      <span className="animate-pulse">{ticker} verisi yükleniyor…</span>
    </div>
  )

  if (error) return (
    <div className="text-center py-16">
      <p className="text-red-400">Hata: {error}</p>
      <button onClick={onBack} className="mt-3 text-sm text-slate-400 hover:text-slate-200 underline">Geri dön</button>
    </div>
  )

  const changePct = data?.change_pct
  const changeColor = changePct >= 0 ? 'text-emerald-400' : 'text-red-400'

  return (
    <div className="space-y-6">
      {/* Başlık */}
      <div className="flex items-center gap-4">
        <button onClick={onBack} className="text-slate-400 hover:text-slate-200 transition-colors text-sm">
          ← Geri
        </button>
        <h2 className="text-2xl font-bold text-slate-100">{ticker}</h2>
        <SignalBadge signal={data?.signal} />
        <span className={`text-lg font-semibold ${changeColor}`}>
          {changePct != null ? `${changePct >= 0 ? '+' : ''}${fmt(changePct)}%` : ''}
        </span>
      </div>

      {/* Sekme geçişi */}
      <div className="flex gap-1 border-b border-slate-800">
        {[['grafik', 'Grafik'], ['teknik', 'Teknik Analiz'], ['haber', 'Haberler & AI']].map(([key, label]) => (
          <button key={key} onClick={() => setTab(key)}
            className={`px-4 py-2 text-sm transition-colors border-b-2 -mb-px ${
              tab === key
                ? 'border-emerald-500 text-emerald-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}>
            {label}
          </button>
        ))}
      </div>

      {tab === 'grafik' && <Chart ticker={ticker} />}

      {tab === 'teknik' && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <Metric label="Fiyat (TL)"  value={fmt(data?.price)} />
            <Metric label="RSI (14)"    value={fmt(data?.rsi)} sub="30↓ aşırı satım · 70↑ aşırı alım" />
            <Metric label="BB Pozisyon" value={fmt(data?.bb_pct)} sub="Bollinger Bandı konumu (0–1)" />
            <Metric label="SMA 20"      value={fmt(data?.sma20)} />
            <Metric label="SMA 50"      value={fmt(data?.sma50)} />
            <Metric label="MACD"        value={fmt(data?.macd)} />
            <Metric label="MACD Signal" value={fmt(data?.macd_signal)} />
            <Metric label="Hacim" value={data?.volume != null ? Number(data.volume).toLocaleString('tr-TR') : '—'} />
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-sm font-semibold text-slate-300">Skor Dağılımı</h3>
            <ScoreBar label="Teknik Skor (%40)"  value={data?.tech_score} />
            <ScoreBar label="ML Skoru (%40)"     value={data?.ml_score} />
            <ScoreBar label="Haber Skoru (%20)"  value={data?.news_score} />
            <div className="border-t border-slate-700 pt-3">
              <ScoreBar label="Nihai Skor" value={data?.final_score} />
            </div>
          </div>
        </>
      )}

      {tab === 'haber' && <NewsPanel ticker={ticker} />}
    </div>
  )
}
