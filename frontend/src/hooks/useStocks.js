import { useState, useEffect, useCallback } from 'react'

// Backend'den hisse listesi çeken hook — limit ve offset değişince otomatik yeniler
export function useStocks(limit, offset = 0) {
  const [data, setData]   = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`/api/stocks?limit=${limit}&offset=${offset}`)
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(`Sunucu hatası ${res.status}: ${body.detail ?? JSON.stringify(body)}`)
      }
      const json = await res.json()
      setData(json.data)
      setTotal(json.total ?? 0)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [limit, offset])

  useEffect(() => { fetchData() }, [fetchData])

  return { data, total, loading, error, refetch: fetchData }
}

// Tek hisse detayını çeken hook
export function useStockDetail(ticker) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!ticker) return
    setLoading(true)
    setError(null)
    fetch(`/api/stocks/${ticker}`)
      .then(async r => {
        if (!r.ok) {
          const body = await r.json().catch(() => ({}))
          throw new Error(`Sunucu hatası ${r.status}: ${body.detail ?? JSON.stringify(body)}`)
        }
        return r.json()
      })
      .then(setData)
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [ticker])

  return { data, loading, error }
}
