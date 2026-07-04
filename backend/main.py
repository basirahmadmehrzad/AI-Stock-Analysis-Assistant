import os
from dotenv import load_dotenv
from pydantic import BaseModel

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from langchain.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import InMemorySaver

import yfinance as yf

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

model = ChatGroq(
    model='llama-3.3-70b-versatile',
    api_key=os.getenv('GROQ_API_KEY')
)

checkpointer = InMemorySaver()


@tool('get_stock_price', description='A function that returns the current stock price based on a ticker symbol.')
def get_stock_price(ticker: str):
    print('get_stock_price tool is being used')
    stock = yf.Ticker(ticker)
    return stock.history()['Close'].iloc[-1]


@tool('get_historical_stock_price', description='A function that returns the current stock price over time based on a ticker symbol and a start and end date.')
def get_historical_stock_price(ticker: str, start_date: str, end_date: str):
    print('get_historical_stock_price tool is being used')
    stock = yf.Ticker(ticker)
    return stock.history(start=start_date, end=end_date).to_dict()


@tool('get_balance_sheet', description='A function that returns the balance sheet based on a ticker symbol.')
def get_balance_sheet(ticker: str):
    print('get_balance_sheet tool is being used')
    stock = yf.Ticker(ticker)
    return stock.balance_sheet


@tool('get_stock_news', description='A function that returns news based on a ticker symbol.')
def get_stock_news(ticker: str):
    print('get_stock_news tool is being used')
    stock = yf.Ticker(ticker)
    return stock.news


agent = create_react_agent(
    model=model,
    checkpointer=checkpointer,
    tools=[get_stock_price, get_historical_stock_price, get_balance_sheet, get_stock_news]
)


class PromptObject(BaseModel):
    content: str
    id: str
    role: str


class RequestObject(BaseModel):
    prompt: PromptObject
    threadId: str
    responseId: str


@app.post('/api/chat')
async def chat(request: RequestObject):
    config = {'configurable': {'thread_id': request.threadId}}

    def generate():
        try:
            for token, _ in agent.stream(
                {'messages': [
                    SystemMessage('You are a stock analysis assistant. You have the ability to get real-time stock prices, historical stock prices (given a date range), news and balance sheet data for a given ticker symbol.'),
                    HumanMessage(request.prompt.content)
                ]},
                stream_mode='messages',
                config=config
            ):
                if token.content:
                    print(f'Streaming token: {token.content[:50]}')
                    yield token.content
        except Exception as e:
            print(f'ERROR in generate: {e}')
            yield f'Error: {str(e)}'

    return StreamingResponse(
        generate(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache, no-transform',
            'Connection': 'keep-alive',
        }
    )


class InvestmentAdvisorRequest(BaseModel):
    budget: float
    timeframe: int  # months


@app.post('/api/investment-advisor')
async def investment_advisor(request: InvestmentAdvisorRequest):
    try:
        timeframe_text = 'long-term' if request.timeframe >= 36 else ('medium-term' if request.timeframe >= 12 else 'short-term')
        
        prompt = f"""Based on the following investment parameters, provide detailed investment recommendations:
- Budget: ${request.budget:,.0f}
- Investment Timeframe: {request.timeframe} months ({timeframe_text})

Please provide:
1. 3-5 stock recommendations with ticker symbols, reasoning, risk level (Low/Medium/High), and allocation percentage
2. 3 broker recommendations with their advantages and best use cases

Format your response as JSON with this structure:
{{
  "stocks": [
    {{"ticker": "AAPL", "name": "Apple Inc.", "reasoning": "...", "riskLevel": "Low", "allocation": 25}},
    ...
  ],
  "brokers": [
    {{"name": "Broker Name", "advantages": ["advantage1", "advantage2"], "fees": "description", "bestFor": "investor type"}}
  ],
  "summary": "Overall strategy recommendation"
}}

Consider current market conditions, the investor's timeframe and budget, and provide evidence-based recommendations."""

        response = agent.invoke(
            {'messages': [
                SystemMessage('You are an expert investment advisor. Provide recommendations in valid JSON format only.'),
                HumanMessage(prompt)
            ]},
            config={'configurable': {'thread_id': f'advisor_{request.budget}_{request.timeframe}'}}
        )
        
        # Extract the response content
        response_text = response['messages'][-1].content
        
        # Try to parse JSON from the response
        import json
        import re
        
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            try:
                recommendation = json.loads(json_match.group())
                return recommendation
            except json.JSONDecodeError:
                pass
        
        # Fallback recommendation
        return {
            "stocks": [
                {"ticker": "VOO", "name": "Vanguard S&P 500 ETF", "reasoning": "Low-cost diversified exposure to 500 large US companies", "riskLevel": "Medium", "allocation": 50},
                {"ticker": "BND", "name": "Vanguard Total Bond Market ETF", "reasoning": "Stable income and portfolio diversification", "riskLevel": "Low", "allocation": 30},
                {"ticker": "VEA", "name": "Vanguard FTSE Developed Markets ETF", "reasoning": "International diversification across developed markets", "riskLevel": "Medium", "allocation": 20}
            ],
            "brokers": [
                {"name": "Fidelity", "advantages": ["Zero commission trades", "Excellent research tools", "Wide range of ETFs"], "fees": "No account minimums", "bestFor": "All investor types"},
                {"name": "Charles Schwab", "advantages": ["User-friendly platform", "Great customer service", "Commission-free trading"], "fees": "No account minimums", "bestFor": "Beginner and intermediate investors"},
                {"name": "Interactive Brokers", "advantages": ["Competitive pricing", "Advanced tools", "Global market access"], "fees": "Low commissions", "bestFor": "Active and professional traders"}
            ],
            "summary": f"For a ${request.budget:,.0f} investment with a {timeframe_text} horizon, consider a diversified portfolio of ETFs combining stocks and bonds for balanced growth and stability."
        }
        
    except Exception as e:
        print(f'ERROR in investment_advisor: {e}')
        raise HTTPException(status_code=500, detail=str(e))



if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8888)