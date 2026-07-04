import { useState } from 'react'
import ChatView from './components/ChatView'
import HomeView from './components/HomeView'
import InvestmentAdvisor from './components/InvestmentAdvisor'
import NewsFeed from './components/NewsFeed'
import './App.css'

type View = 'home' | 'chat' | 'advisor' | 'news'

function App() {
  const [activeView, setActiveView] = useState<View>('home')

  return (
    <div className="app-container">
      <nav className="nav-bar">
        <div className="nav-brand" onClick={() => setActiveView('home')}>
          <div className="brand-icon">📈</div>
          <div className="brand-text">
            <h1>Northstar Capital AI</h1>
            <p>Professional market intelligence and investment guidance</p>
          </div>
        </div>

        <div className="nav-tabs">
          <button className={`nav-tab ${activeView === 'home' ? 'active' : ''}`} onClick={() => setActiveView('home')}>
            Home
          </button>
          <button className={`nav-tab ${activeView === 'chat' ? 'active' : ''}`} onClick={() => setActiveView('chat')}>
            Ask Market
          </button>
          <button className={`nav-tab ${activeView === 'advisor' ? 'active' : ''}`} onClick={() => setActiveView('advisor')}>
            Investment AI Advisor
          </button>
          <button className={`nav-tab ${activeView === 'news' ? 'active' : ''}`} onClick={() => setActiveView('news')}>
            Stock News
          </button>
        </div>
      </nav>

      <main className="main-content">
        {activeView === 'home' && <HomeView onNavigate={setActiveView} />}
        {activeView === 'chat' && <ChatView />}
        {activeView === 'advisor' && <InvestmentAdvisor />}
        {activeView === 'news' && <NewsFeed />}
      </main>
    </div>
  )
}

export default App