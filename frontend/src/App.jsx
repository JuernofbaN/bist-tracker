import { useState } from 'react'
import StockTable from './components/StockTable'
import StockDetail from './components/StockDetail'
import Header from './components/Header'

// Ana uygulama — seçili hisse state'i, sayfalama ve limit yönetimi
export default function App() {
  const [selected, setSelected] = useState(null)
  const [limit, setLimit]       = useState(20)
  const [offset, setOffset]     = useState(0)

  // Limit değişince sayfayı sıfırla
  const handleSetLimit = (n) => { setLimit(n); setOffset(0) }

  return (
    <div className="min-h-screen bg-[#0f1117] text-slate-200">
      <Header limit={limit} setLimit={handleSetLimit} />

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {selected ? (
          <StockDetail ticker={selected} onBack={() => setSelected(null)} />
        ) : (
          <StockTable limit={limit} offset={offset} setOffset={setOffset} onSelect={setSelected} />
        )}
      </main>
    </div>
  )
}
