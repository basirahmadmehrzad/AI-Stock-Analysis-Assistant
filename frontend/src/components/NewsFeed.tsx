const newsItems = [
  {
    title: 'Markets hold steady as rate-cut expectations shift',
    summary: 'Volatility remains elevated as investors digest macro data and central bank commentary.',
    tag: 'Macro'
  },
  {
    title: 'Technology shares lead a defensive rotation',
    summary: 'Large-cap tech names continue to attract capital as earnings confidence improves.',
    tag: 'Tech'
  },
  {
    title: 'Energy and industrials regain attention',
    summary: 'Sector rotation is creating opportunities in cyclical names after a pullback.',
    tag: 'Sector'
  }
]

export default function NewsFeed() {
  return (
    <div className="news-shell">
      <section className="news-hero">
        <div>
          <span className="eyebrow">Market Pulse</span>
          <h2>Live stock news and momentum context</h2>
          <p>Stay informed with concise updates that matter for positioning and risk awareness.</p>
        </div>
      </section>

      <div className="news-grid">
        {newsItems.map(item => (
          <article key={item.title} className="news-card">
            <span className="news-tag">{item.tag}</span>
            <h3>{item.title}</h3>
            <p>{item.summary}</p>
          </article>
        ))}
      </div>
    </div>
  )
}
