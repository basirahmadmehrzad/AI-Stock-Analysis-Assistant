type View = 'home' | 'chat' | 'advisor' | 'news'

interface HomeViewProps {
  onNavigate: (view: View) => void
}

const highlights = [
  'AI-assisted market summaries',
  'Budget-aware investment routing',
  'Plain-language broker guidance',
  'News-driven decision support'
]

const metrics = [
  { label: 'Market pulse', value: 'Live' },
  { label: 'Advisor mode', value: 'Personalized' },
  { label: 'Risk posture', value: 'Balanced' }
]

export default function HomeView({ onNavigate }: HomeViewProps) {
  return (
    <div className="home-shell">
      <section className="hero-card">
        <div className="hero-copy">
          <span className="eyebrow">Northstar Capital AI</span>
          <h2>Invest with clarity. Decide with confidence.</h2>
          <p>
            A premium, research-led experience for investors who want fast market context,
            tailored recommendations, and a calm, professional interface.
          </p>

          <div className="hero-actions">
            <button className="primary-btn" onClick={() => onNavigate('advisor')}>
              Explore AI Advisor
            </button>
            <button className="secondary-btn" onClick={() => onNavigate('news')}>
              View Market News
            </button>
          </div>

          <div className="highlights-grid">
            {highlights.map(item => (
              <div key={item} className="highlight-pill">{item}</div>
            ))}
          </div>
        </div>

        <div className="hero-visual">
          <img
            src="https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=900&q=80"
            alt="Financial analysis workspace"
          />
          <div className="hero-overlay-card">
            <p>Recommended for you</p>
            <strong>Diversified growth portfolio</strong>
            <span>Balanced risk, long-horizon idea generation</span>
          </div>
        </div>
      </section>

      <section className="info-grid">
        <div className="info-card">
          <h3>What this platform does</h3>
          <p>
            It combines AI-generated market interpretations, risk-aware investment ideas,
            and news-driven context so you can make faster, more informed decisions.
          </p>
        </div>

        <div className="info-card">
          <h3>Important disclaimer</h3>
          <p>
            These recommendations are informational only. We do not provide personalized
            financial advice, and we do not take responsibility for your investment outcomes.
            Please consult a licensed professional before acting on any suggestion.
          </p>
        </div>
      </section>

      <section className="metrics-row">
        {metrics.map(metric => (
          <div key={metric.label} className="metric-pill">
            <span>{metric.label}</span>
            <strong>{metric.value}</strong>
          </div>
        ))}
      </section>

      <section className="home-quick-access">
        <div className="quick-card" onClick={() => onNavigate('chat')}>
          <h3>Ask Market</h3>
          <p>Get quick insights for stocks, sectors, and market news.</p>
        </div>
        <div className="quick-card" onClick={() => onNavigate('advisor')}>
          <h3>AI Investment Advisor</h3>
          <p>Enter your budget and horizon for tailored stock and broker ideas.</p>
        </div>
        <div className="quick-card" onClick={() => onNavigate('news')}>
          <h3>Stock News Feed</h3>
          <p>Read concise market updates and changes that can matter.</p>
        </div>
      </section>
    </div>
  )
}
