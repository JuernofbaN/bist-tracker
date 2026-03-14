import { useEffect, useRef, useState } from 'react'
import { createChart, CandlestickSeries, HistogramSeries } from 'lightweight-charts'

const PERIODS = ['1mo', '3mo', '6mo', '1y', '2y']

// TradingView Lightweight Charts tabanlı mum + hacim grafik bileşeni
export default function Chart({ ticker }) {
  const containerRef = useRef(null)
  const chartRef     = useRef(null)
  const candleRef    = useRef(null)
  const volumeRef    = useRef(null)

  const [period, setPeriod]   = useState('3mo')
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  // Chart'ı bir kez oluştur, bileşen unmount olunca temizle
  useEffect(() => {
    if (!containerRef.current) return

    const chart = createChart(containerRef.current, {
      layout: {
        background: { color: '#0f1117' },
        textColor:  '#94a3b8',
      },
      grid: {
        vertLines:  { color: '#1e293b' },
        horzLines:  { color: '#1e293b' },
      },
      crosshair: { mode: 1 },
      rightPriceScale: { borderColor: '#334155' },
      timeScale: {
        borderColor:     '#334155',
        timeVisible:     true,
        secondsVisible:  false,
      },
      width:  containerRef.current.clientWidth,
      height: 380,
    })

    // Mum serisi — yeşil/kırmızı Türk borsası renkleri
    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor:        '#10b981',
      downColor:      '#ef4444',
      borderUpColor:  '#10b981',
      borderDownColor:'#ef4444',
      wickUpColor:    '#10b981',
      wickDownColor:  '#ef4444',
    })

    // Hacim serisi — alt panelde şeffaf çubuklar
    const volumeSeries = chart.addSeries(HistogramSeries, {
      color:    '#334155',
      priceFormat: { type: 'volume' },
      priceScaleId: 'volume',
    })
    chart.priceScale('volume').applyOptions({
      scaleMargins: { top: 0.85, bottom: 0 },
    })

    chartRef.current  = chart
    candleRef.current = candleSeries
    volumeRef.current = volumeSeries

    // Pencere boyutu değişince chart genişliğini güncelle
    const onResize = () => chart.applyOptions({ width: containerRef.current?.clientWidth || 600 })
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      chart.remove()
    }
  }, [])

  // Period veya ticker değişince veriyi yeniden çek
  useEffect(() => {
    if (!candleRef.current) return
    setLoading(true)
    setError(null)

    fetch(`/api/stocks/${ticker}/chart?period=${period}`)
      .then(r => r.json())
      .then(data => {
        const candles = data.candles ?? []
        // Mum verisi
        candleRef.current.setData(candles.map(c => ({
          time:  c.time,
          open:  c.open,
          high:  c.high,
          low:   c.low,
          close: c.close,
        })))
        // Hacim verisi — yükselen mumlar yeşil, düşenler kırmızı
        volumeRef.current.setData(candles.map(c => ({
          time:  c.time,
          value: c.volume,
          color: c.close >= c.open ? '#10b98133' : '#ef444433',
        })))
        chartRef.current.timeScale().fitContent()
      })
      .catch(() => setError('Grafik verisi alınamadı'))
      .finally(() => setLoading(false))
  }, [ticker, period])

  return (
    <div className="space-y-3">
      {/* Periyot seçici */}
      <div className="flex items-center gap-2">
        <span className="text-xs text-slate-400">Periyot:</span>
        {PERIODS.map(p => (
          <button key={p} onClick={() => setPeriod(p)}
            className={`px-2.5 py-1 rounded text-xs transition-colors ${
              period === p
                ? 'bg-emerald-500 text-white'
                : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
            }`}>
            {p}
          </button>
        ))}
        {loading && <span className="text-xs text-slate-500 animate-pulse ml-2">Yükleniyor…</span>}
      </div>

      {/* Grafik alanı */}
      {error
        ? <p className="text-red-400 text-xs py-4">{error}</p>
        : <div ref={containerRef} className="rounded-xl overflow-hidden border border-slate-800" />
      }
    </div>
  )
}
