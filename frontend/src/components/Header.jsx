import { useState, useEffect } from 'react'

// Dönen SVG spinner ikonu
function Spinner() {
  return (
    <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24" fill="none">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor"
        d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
    </svg>
  )
}

// ML modelinin eğitim durumunu polling ile takip eden küçük hook
function useMlStatus() {
  const [status, setStatus]   = useState(null)
  const [training, setTraining] = useState(false)
  const [done, setDone]       = useState(false)  // eğitim yeni bitişini göster

  const fetchStatus = async () => {
    try {
      const r = await fetch('/api/ml/status')
      setStatus(await r.json())
    } catch { }
  }

  const pollTraining = async () => {
    try {
      const r = await fetch('/api/ml/train/status')
      const d = await r.json()
      if (training && !d.running) {
        // Eğitim bitti — model durumunu güncelle ve kısa başarı bildirimi göster
        setDone(true)
        fetchStatus()
        setTimeout(() => setDone(false), 3000)
      }
      setTraining(d.running)
    } catch { }
  }

  useEffect(() => {
    fetchStatus()
    const iv = setInterval(pollTraining, 2000)
    return () => clearInterval(iv)
  }, [training])

  const startTraining = async () => {
    setTraining(true)
    setDone(false)
    await fetch('/api/ml/train', { method: 'POST' })
  }

  return { status, training, done, startTraining }
}

// Üst başlık — uygulama adı + hisse sayısı seçimi + ML model paneli
export default function Header({ limit, setLimit }) {
  const { status, training, done, startTraining } = useMlStatus()

  return (
    <>
      <header className="border-b border-slate-800 bg-[#0f1117]/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between gap-4">

          {/* Logo */}
          <div className="flex items-center gap-2 shrink-0">
            <span className="text-emerald-400 text-xl font-bold">📈</span>
            <h1 className="text-lg font-semibold tracking-tight">BIST Tracker</h1>
          </div>

          {/* ML model durumu + eğit butonu */}
          <div className="flex items-center gap-2 text-xs">
            {status && (
              <span className={`px-2 py-0.5 rounded border transition-colors ${
                done
                  ? 'bg-emerald-500/20 border-emerald-400/50 text-emerald-300'
                  : status.trained
                    ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                    : 'bg-slate-700/40 border-slate-600 text-slate-400'
              }`}>
                {done ? '✓ Model hazır!' : status.trained ? `ML ✓ ${status.model_size_kb} KB` : 'ML model yok'}
              </span>
            )}

            <button
              onClick={startTraining}
              disabled={training}
              className={`flex items-center gap-1.5 px-3 py-1 rounded border text-xs transition-colors ${
                training
                  ? 'border-yellow-500/40 bg-yellow-500/10 text-yellow-400 cursor-not-allowed'
                  : 'border-slate-600 bg-slate-800 text-slate-300 hover:border-slate-400'
              }`}
            >
              {training ? <><Spinner /> Eğitiliyor…</> : '🧠 Modeli Eğit'}
            </button>
          </div>

          {/* Hisse sayısı seçici */}
          <div className="flex items-center gap-2 text-sm shrink-0">
            <span className="text-slate-400">Hisse:</span>
            {[10, 20, 50].map(n => (
              <button
                key={n}
                onClick={() => setLimit(n)}
                className={`px-3 py-1 rounded-full transition-colors ${
                  limit === n
                    ? 'bg-emerald-500 text-white'
                    : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {n}
              </button>
            ))}
          </div>
        </div>
      </header>

      {/* Eğitim devam ederken ekranın üstüne tam genişlik banner */}
      {training && (
        <div className="bg-yellow-500/10 border-b border-yellow-500/20 px-4 py-2 flex items-center justify-center gap-2 text-xs text-yellow-300">
          <Spinner />
          <span>Model eğitiliyor — 100+ hisse için 3 yıllık veri indiriliyor, birkaç dakika sürebilir…</span>
        </div>
      )}
    </>
  )
}
