import { useCallback, useEffect, useState } from 'react'

interface NewsItem {
  title: string
  summary: string
  publisher: string
  link: string | null
}

const quickTickers = ['AAPL', 'MSFT', 'NVDA', 'TSLA']

export default function NewsFeed() {
  const [ticker, setTicker] = useState('AAPL') // the ticker whose news is shown
  const [input, setInput] = useState('AAPL')   // what the user is typing
  const [items, setItems] = useState<NewsItem[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // Ask the backend for the news of one ticker
  const load = useCallback(async (symbol: string) => {
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`/api/news/${encodeURIComponent(symbol)}`)
      if (!response.ok) throw new Error('Request failed')
      const data = await response.json()
      setItems(data.items)
    } catch {
      setItems([])
      setError('Could not load news. Check the ticker and that the backend is running on localhost:8888.')
    } finally {
      setLoading(false)
    }
  }, [])

  // Load the news whenever the ticker changes
  useEffect(() => {
    load(ticker)
  }, [ticker, load])

  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    const symbol = input.trim().toUpperCase()
    if (symbol) setTicker(symbol)
  }

  return (
    <div className="news-shell">
      <section className="news-hero">
        <div>
          <span className="eyebrow">Market Pulse</span>
          <h2>Latest news for {ticker}</h2>
          <p>Recent headlines from Yahoo Finance for the ticker you choose.</p>

          <form onSubmit={submit} className="news-form">
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              placeholder="Ticker, e.g. AAPL"
              maxLength={10}
              className="form-input"
            />
            <button type="submit" className="submit-button" disabled={loading}>
              Search
            </button>
          </form>

          <div className="news-quick">
            {quickTickers.map(t => (
              <button
                key={t}
                type="button"
                className="suggestion-chip"
                onClick={() => {
                  setInput(t)
                  setTicker(t)
                }}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      </section>

      {loading && <p className="news-status">Loading…</p>}
      {error && <div className="notice notice-warning">{error}</div>}
      {!loading && !error && items.length === 0 && (
        <p className="news-status">No recent news found for {ticker}.</p>
      )}

      <div className="news-grid">
        {items.map(item => (
          <article key={item.title} className="news-card">
            {item.publisher && <span className="news-tag">{item.publisher}</span>}
            <h3>{item.title}</h3>
            {item.summary && <p>{item.summary}</p>}
            {item.link && (
              <a href={item.link} target="_blank" rel="noreferrer" className="news-link">
                Read more →
              </a>
            )}
          </article>
        ))}
      </div>
    </div>
  )
}