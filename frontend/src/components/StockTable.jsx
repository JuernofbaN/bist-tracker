import { useState } from 'react'
import { useStocks } from '../hooks/useStocks'
import SignalBadge from './SignalBadge'

// Sayıyı iki ondalıklı string'e çevirir; null/undefined için '—' döner
const fmt = (v, decimals = 2) => v != null ? Number(v).toFixed(decimals) : '—'

// -2..+2 skoru renkli metin olarak gösterir
function Score({ value, label }) {
  if (value == null) return <span className="text-slate-600 text-xs">—</span>
  const color = value > 0.3 ? 'text-emerald-400' : value < -0.3 ? 'text-red-400' : 'text-slate-400'
  return (
    <span className="flex flex-col items-center leading-tight">
      <span className="text-[10px] text-slate-500">{label}</span>
      <span className={`text-xs font-medium ${color}`}>{value > 0 ? '+' : ''}{fmt(value)}</span>
    </span>
  )
}

// Üç skorun yan yana kompakt özeti + nihai skor
function ScoreBreakdown({ tech, ml, final: fin }) {
  const finColor = fin > 0.3 ? 'text-emerald-300' : fin < -0.3 ? 'text-red-300' : 'text-slate-300'
  return (
    <div className="flex items-center gap-2">
      <div className="flex gap-1.5">
        <Score value={tech} label="Tek" />
        <Score value={ml}   label="ML" />
      </div>
      <span className="text-slate-700">│</span>
      <span className={`text-sm font-semibold ${finColor}`}>
        {fin != null ? (fin > 0 ? '+' : '') + fmt(fin) : '—'}
      </span>
    </div>
  )
}

// Değişim yüzdesini + / - rengiyle göster
function Change({ pct }) {
  if (pct == null) return <span className="text-slate-500">—</span>
  const pos = pct >= 0
  return (
    <span className={pos ? 'text-emerald-400' : 'text-red-400'}>
      {pos ? '+' : ''}{fmt(pct)}%
    </span>
  )
}

// Sıralama için kullanılan sütun başlığı — tıklayınca yön değiştirir
function SortTh({ label, col, sort, setSort }) {
  const active = sort.col === col
  return (
    <th
      className="px-3 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider cursor-pointer select-none hover:text-slate-200 transition-colors"
      onClick={() => setSort(s => ({ col, dir: s.col === col && s.dir === 'asc' ? 'desc' : 'asc' }))}
    >
      {label}
      {active && <span className="ml-1 opacity-60">{sort.dir === 'asc' ? '↑' : '↓'}</span>}
    </th>
  )
}

// Hisse listesi tablosu — sıralama, arama, sayfalama, satıra tıklayınca detay açma
export default function StockTable({ limit, offset, setOffset, onSelect }) {
  const { data, total, loading, error, refetch } = useStocks(limit, offset)
  const [search, setSearch] = useState('')
  const [sort, setSort] = useState({ col: 'final_score', dir: 'desc' })

  const page     = Math.floor(offset / limit) + 1
  const maxPage  = Math.ceil(total / limit)
  const hasPrev  = offset > 0
  const hasNext  = offset + limit < total

  // Arama filtresi
  const filtered = data.filter(s =>
    s.ticker.toLowerCase().includes(search.toLowerCase())
  )

  // Seçili sütuna göre sırala
  const sorted = [...filtered].sort((a, b) => {
    const va = a[sort.col] ?? -Infinity
    const vb = b[sort.col] ?? -Infinity
    return sort.dir === 'asc' ? va - vb : vb - va
  })

  if (loading) return (
    <div className="flex items-center justify-center h-64 text-slate-400">
      <span className="animate-pulse">Veriler yükleniyor…</span>
    </div>
  )

  if (error) return (
    <div className="text-center py-16 space-y-3">
      <p className="text-red-400">Hata: {error}</p>
      <button onClick={refetch} className="text-sm text-slate-400 hover:text-slate-200 underline">
        Tekrar dene
      </button>
    </div>
  )

  return (
    <div className="space-y-4">
      {/* Arama + yenile */}
      <div className="flex items-center gap-3">
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Hisse ara… (örn. THYAO)"
          className="flex-1 bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-sm placeholder-slate-500 outline-none focus:border-emerald-500 transition-colors"
        />
        <button
          onClick={refetch}
          className="bg-slate-800 border border-slate-700 hover:border-slate-500 rounded-lg px-4 py-2 text-sm text-slate-300 transition-colors"
        >
          ↻ Yenile
        </button>
        <span className="text-xs text-slate-500">{sorted.length} hisse</span>
      </div>

      {/* Sayfalama */}
      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-500">
          Sayfa {page} / {maxPage || 1} · Toplam {total} hisse
        </span>
        <div className="flex gap-2">
          <button
            onClick={() => setOffset(o => Math.max(0, o - limit))}
            disabled={!hasPrev || loading}
            className="px-3 py-1.5 text-sm rounded-lg border border-slate-700 bg-slate-800 text-slate-300
                       hover:border-slate-500 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          >
            ← Önceki
          </button>
          <button
            onClick={() => setOffset(o => o + limit)}
            disabled={!hasNext || loading}
            className="px-3 py-1.5 text-sm rounded-lg border border-slate-700 bg-slate-800 text-slate-300
                       hover:border-slate-500 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          >
            Sonraki →
          </button>
        </div>
      </div>

      {/* Tablo */}
      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-sm">
          <thead className="bg-slate-900/60">
            <tr>
              <th className="px-3 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Hisse</th>
              <SortTh label="Fiyat"      col="price"       sort={sort} setSort={setSort} />
              <SortTh label="Değişim %"  col="change_pct"  sort={sort} setSort={setSort} />
              <SortTh label="RSI"        col="rsi"         sort={sort} setSort={setSort} />
              <SortTh label="BB %"       col="bb_pct"      sort={sort} setSort={setSort} />
              <SortTh label="Nihai Skor" col="final_score" sort={sort} setSort={setSort} />
              <th className="px-3 py-3 text-left text-xs font-medium text-slate-400 uppercase tracking-wider">Sinyal</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {sorted.map(s => (
              <tr
                key={s.ticker}
                onClick={() => onSelect(s.ticker)}
                className="hover:bg-slate-800/50 cursor-pointer transition-colors"
              >
                <td className="px-3 py-3 font-semibold text-slate-100">{s.ticker}</td>
                <td className="px-3 py-3 text-slate-300">{fmt(s.price)}</td>
                <td className="px-3 py-3"><Change pct={s.change_pct} /></td>
                <td className="px-3 py-3 text-slate-300">{fmt(s.rsi)}</td>
                <td className="px-3 py-3 text-slate-300">{fmt(s.bb_pct)}</td>
                <td className="px-3 py-3">
                  <ScoreBreakdown tech={s.tech_score} ml={s.ml_score} final={s.final_score} />
                </td>
                <td className="px-3 py-3"><SignalBadge signal={s.signal} /></td>
              </tr>
            ))}
          </tbody>
        </table>

        {sorted.length === 0 && (
          <p className="text-center py-10 text-slate-500">Sonuç bulunamadı.</p>
        )}
      </div>
    </div>
  )
}
