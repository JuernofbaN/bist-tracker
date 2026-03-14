// 5 seviyeli sinyal rozetleri — Kesin Al'dan Kesin Sat'a
const SIGNAL_CONFIG = {
  KESIN_AL:  { cls: 'bg-emerald-500/30 text-emerald-300 border border-emerald-400/60', label: '⬆ Kesin Al' },
  AL:        { cls: 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40', label: 'Al' },
  NOTR:      { cls: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/40',   label: 'Nötr' },
  SAT:       { cls: 'bg-red-500/20 text-red-400 border border-red-500/40',             label: 'Sat' },
  KESIN_SAT: { cls: 'bg-red-500/30 text-red-300 border border-red-400/60',             label: '⬇ Kesin Sat' },
}

export default function SignalBadge({ signal }) {
  const cfg = SIGNAL_CONFIG[signal]
  const cls = cfg ? cfg.cls : 'bg-slate-700/50 text-slate-400 border border-slate-600'
  const label = cfg ? cfg.label : (signal ?? '—')
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-semibold ${cls}`}>
      {label}
    </span>
  )
}
