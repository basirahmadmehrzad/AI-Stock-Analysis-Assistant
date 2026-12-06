import { useState } from 'react'

interface InvestmentRecommendation {
  stocks: Array<{
    ticker: string
    name: string
    reasoning: string
    riskLevel: string
    allocation: number
  }>
  brokers: Array<{
    name: string
    advantages: string[]
    fees: string
    bestFor: string
  }>
  summary: string
  fallback?: boolean // FIX: the backend sets this to true when the answer is only a generic example
}

export default function InvestmentAdvisor() {
  const [budget, setBudget] = useState('')
  const [timeframe, setTimeframe] = useState('12')
  const [loading, setLoading] = useState(false)
  const [recommendation, setRecommendation] = useState<InvestmentRecommendation | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!budget || !timeframe) return

    setLoading(true)
    try {
      const response = await fetch('/api/investment-advisor', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          budget: parseFloat(budget),
          timeframe: parseInt(timeframe)
        })
      })

      if (!response.ok) throw new Error('Failed to get recommendations')
      const data = await response.json()
      setRecommendation(data)
    } catch (error) {
      console.error('Error:', error)
      alert('Error getting recommendations. Check the backend.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="advisor-container">
      <div className="advisor-form-section">
        <h2>💰 Investment Advisor</h2>
        <p>Tell us about your investment goals, and we'll recommend stocks and brokers tailored to you.</p>

        <form onSubmit={handleSubmit} className="advisor-form">
          <div className="form-group">
            <label htmlFor="budget">Investment Budget ($)</label>
            <input
              id="budget"
              type="number"
              min="100"
              step="100"
              value={budget}
              onChange={e => setBudget(e.target.value)}
              placeholder="Enter your investment amount"
              disabled={loading}
              className="form-input"
            />
          </div>

          <div className="form-group">
            <label htmlFor="timeframe">Investment Timeframe</label>
            <select
              id="timeframe"
              value={timeframe}
              onChange={e => setTimeframe(e.target.value)}
              disabled={loading}
              className="form-select"
            >
              <option value="3">3 months (Short-term)</option>
              <option value="6">6 months (Short-term)</option>
              <option value="12">1 year (Medium-term)</option>
              <option value="36">3 years (Medium-term)</option>
              <option value="60">5 years (Long-term)</option>
              <option value="120">10+ years (Long-term)</option>
            </select>
          </div>

          <button type="submit" disabled={loading || !budget} className="submit-button">
            {loading ? '⏳ Analyzing...' : '🔍 Get Recommendations'}
          </button>
        </form>
      </div>

      {recommendation && (
        <div className="advisor-results">
          {/* FIX: tell the user when this is only a generic example portfolio */}
          {recommendation.fallback && (
            <div className="notice notice-warning">
              The AI response could not be used, so this is a generic example portfolio.
              Try again in a moment.
            </div>
          )}

          <div className="results-section">
            <h3>📈 Stock Recommendations</h3>
            <p className="section-summary">{recommendation.summary}</p>

            <div className="stocks-grid">
              {recommendation.stocks.map((stock, idx) => (
                <div key={idx} className="stock-card">
                  <div className="stock-header">
                    <h4>{stock.ticker}</h4>
                    <span className={`risk-badge risk-${stock.riskLevel.toLowerCase()}`}>
                      {stock.riskLevel}
                    </span>
                  </div>
                  <p className="stock-name">{stock.name}</p>
                  <p className="stock-reasoning">{stock.reasoning}</p>
                  <div className="allocation-bar">
                    <div
                      className="allocation-fill"
                      style={{ width: `${stock.allocation}%` }}
                    ></div>
                    <span className="allocation-label">{stock.allocation}%</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="results-section">
            <h3>🏦 Recommended Brokers</h3>
            <div className="brokers-grid">
              {recommendation.brokers.map((broker, idx) => (
                <div key={idx} className="broker-card">
                  <h4>{broker.name}</h4>
                  <p className="broker-fees">{broker.fees}</p>
                  <p className="broker-best-for"><strong>Best for:</strong> {broker.bestFor}</p>
                  <ul className="broker-advantages">
                    {broker.advantages.map((adv, i) => (
                      <li key={i}>✓ {adv}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* FIX: disclaimer on the page where the recommendations appear */}
      <p className="advisor-disclaimer">
        For information only, not personal financial advice. Investing involves risk,
        including loss of principal. Consult a licensed professional before acting.
      </p>
    </div>
  )
}