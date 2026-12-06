# =====================================================================
# AI Stock Analysis Assistant - Backend (FastAPI + LangGraph + Groq)
# =====================================================================
import json
import logging
import os
import re
from typing import Literal

import uvicorn
import yfinance as yf
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException  # fix HTTPException was used but never imported
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain.tools import tool
from langchain_core.messages import AIMessageChunk, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel, Field, ValidationError

#Read variables from backend/.env (for example GROQ_API_KEY)
load_dotenv()

# FIX: use logging instead of print(), so messages have a level and a name
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("stock-assistant")

# FIX: fail early with a clear message if the API key is missing,
# instead of crashing later with a confusing error
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing. Copy .env.example to .env and add your key.")

app = FastAPI(title="AI Stock Analysis Assistant")

# FIX: CORS used to allow every website ("*"). Now only your own frontend
# may call this API. For deployment, set ALLOWED_ORIGINS in .env,
# for example : ALLOWED_ORIGINS=https://my-site.com
allowed_origins = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,  # we don't use cookies, so no need to allow them
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

# The AI model (Llama 3.3 running on Groq)
model = ChatGroq(model="llama-3.3-70b-versatile", api_key=GROQ_API_KEY)

# Stores each chat's history in memory, keyed by thread id
checkpointer = InMemorySaver()

# FIX: the system prompt now lives here and is given to the agent ONCE.
# Before, it was added to the saved history on every request, so it piled up.
CHAT_SYSTEM_PROMPT = (
    "You are a stock analysis assistant. You can get real-time stock prices, historical "
    "stock prices (given a date range), news and balance sheet data for a ticker symbol. "
    "Use the tools for facts instead of guessing. You provide information, not personal "
    "financial advice."
)


# =====================================================================
# TOOLS the AI agent can call
# FIX: every tool now returns a plain string / JSON. Before, they returned
# numpy numbers and DataFrames, which can fail to serialize.
# They also handle empty results and errors instead of crashing.
# =====================================================================
@tool("get_stock_price", description="Returns the latest closing price for a ticker symbol.")
def get_stock_price(ticker: str) -> str:
    log.info("tool get_stock_price(%s)", ticker)
    try:
        hist = yf.Ticker(ticker).history(period="5d")
        if hist.empty:  # wrong ticker or no data
            return f"No price data found for '{ticker}'. Check the ticker symbol."
        return f"{ticker.upper()} latest close: {float(hist['Close'].iloc[-1]):.2f}"
    except Exception as e:
        return f"Could not fetch price for '{ticker}': {e}"


@tool(
    "get_historical_stock_price",
    description="Returns daily closing prices for a ticker between start_date and end_date (YYYY-MM-DD).",
)
def get_historical_stock_price(ticker: str, start_date: str, end_date: str) -> str:
    log.info("tool get_historical_stock_price(%s, %s, %s)", ticker, start_date, end_date)
    try:
        hist = yf.Ticker(ticker).history(start=start_date, end=end_date)
        if hist.empty:
            return f"No data for '{ticker}' between {start_date} and {end_date}."
        # Keep only the closing price, with the date turned into text
        closes = {d.strftime("%Y-%m-%d"): round(float(v), 2) for d, v in hist["Close"].items()}
        # Very long histories are thinned out so the AI doesn't get flooded
        if len(closes) > 60:
            keys = list(closes)
            step = len(keys) // 60 + 1
            closes = {k: closes[k] for k in keys[::step]}
        return json.dumps(closes)
    except Exception as e:
        return f"Could not fetch history for '{ticker}': {e}"


@tool("get_balance_sheet", description="Returns the most recent balance sheet for a ticker symbol.")
def get_balance_sheet(ticker: str) -> str:
    log.info("tool get_balance_sheet(%s)", ticker)
    try:
        sheet = yf.Ticker(ticker).balance_sheet
        if sheet is None or sheet.empty:
            return f"No balance sheet found for '{ticker}'."
        latest = sheet.iloc[:, 0].dropna()  # first column = most recent period
        return json.dumps({str(k): float(v) for k, v in latest.items()})
    except Exception as e:
        return f"Could not fetch balance sheet for '{ticker}': {e}"


def fetch_news(ticker: str, limit: int = 6) -> list[dict]:
    """Get recent news and return it in one simple format.
    yfinance changed its news format between versions, so we handle both.
    Used by the AI tool below AND by the /api/news endpoint."""
    items = []
    for raw in (yf.Ticker(ticker).news or [])[:limit]:
        content = raw.get("content", raw)  # new format nests data under "content"
        title = content.get("title")
        if not title:
            continue
        link = (
            (content.get("canonicalUrl") or {}).get("url")
            or (content.get("clickThroughUrl") or {}).get("url")
            or content.get("link")
        )
        items.append(
            {
                "title": title,
                "summary": content.get("summary") or "",
                "publisher": (content.get("provider") or {}).get("displayName")
                or content.get("publisher")
                or "",
                "link": link,
            }
        )
    return items


@tool("get_stock_news", description="Returns recent news headlines for a ticker symbol.")
def get_stock_news(ticker: str) -> str:
    log.info("tool get_stock_news(%s)", ticker)
    try:
        news = fetch_news(ticker)
        return json.dumps(news) if news else f"No recent news found for '{ticker}'."
    except Exception as e:
        return f"Could not fetch news for '{ticker}': {e}"


# The chat agent: the model + the tools + memory + the system prompt
agent = create_react_agent(
    model=model,
    checkpointer=checkpointer,
    tools=[get_stock_price, get_historical_stock_price, get_balance_sheet, get_stock_news],
    prompt=CHAT_SYSTEM_PROMPT,
)


# =====================================================================
# CHAT ENDPOINT
# =====================================================================
class PromptObject(BaseModel):
    # FIX: limits so nobody can send an empty or gigantic message
    content: str = Field(min_length=1, max_length=4000)
    id: str
    role: str


class RequestObject(BaseModel):
    prompt: PromptObject
    threadId: str = Field(min_length=1, max_length=100)
    responseId: str


# FIX: "def" instead of "async def". The agent is blocking code, and FastAPI
# runs a normal "def" in a separate thread so it doesn't freeze the server.
@app.post("/api/chat")
def chat(request: RequestObject):
    # One thread id = one conversation. The frontend sends a different id per tab.
    config = {"configurable": {"thread_id": request.threadId}}

    def generate():
        try:
            for chunk, metadata in agent.stream(
                # FIX: send ONLY the user's message (the system prompt is on the agent)
                {"messages": [HumanMessage(request.prompt.content)]},
                stream_mode="messages",
                config=config,
            ):
                # FIX: only stream the AI's own words. Before, raw tool results
                # (dataframes, news JSON) were streamed into the chat as well.
                if (
                    isinstance(chunk, AIMessageChunk)
                    and metadata.get("langgraph_node") == "agent"
                    and isinstance(chunk.content, str)
                    and chunk.content
                ):
                    yield chunk.content
        except Exception as e:
            log.exception("chat failed")
            yield f"\n\nError: {e}"

    return StreamingResponse(
        generate(),
        # FIX: we send plain text, not real Server-Sent Events, so say so
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )


# =====================================================================
# NEWS ENDPOINT (new): real headlines for the Stock News page
# =====================================================================
@app.get("/api/news/{ticker}")
def news(ticker: str):
    # Only allow letters, digits, dot and dash, max 10 characters
    if not re.fullmatch(r"[A-Za-z0-9.\-]{1,10}", ticker):
        raise HTTPException(status_code=400, detail="Invalid ticker symbol.")
    try:
        return {"ticker": ticker.upper(), "items": fetch_news(ticker)}
    except Exception as e:
        log.exception("news failed")
        raise HTTPException(status_code=502, detail=f"Could not load news: {e}")


# =====================================================================
# INVESTMENT ADVISOR
# =====================================================================
class InvestmentAdvisorRequest(BaseModel):
    # FIX: validate the input (no negative budgets, no nonsense timeframes)
    budget: float = Field(gt=0, le=1_000_000_000)
    timeframe: int = Field(gt=0, le=600)  # in months


# FIX: these models describe what the AI's answer MUST look like.
# If the AI returns something else, validation fails and we use the fallback.
class StockPick(BaseModel):
    ticker: str
    name: str
    reasoning: str
    riskLevel: Literal["Low", "Medium", "High"]
    allocation: float = Field(ge=0, le=100)


class BrokerPick(BaseModel):
    name: str
    advantages: list[str]
    fees: str
    bestFor: str


class Recommendation(BaseModel):
    stocks: list[StockPick] = Field(min_length=1)
    brokers: list[BrokerPick] = Field(min_length=1)
    summary: str
    fallback: bool = False  # True means "this is a generic example, not an AI answer"


def timeframe_label(months: int) -> str:
    # FIX: now matches the labels in the frontend dropdown.
    # Before, 36 months was "long-term" here but "Medium-term" in the UI.
    if months >= 60:
        return "long-term"
    if months >= 12:
        return "medium-term"
    return "short-term"


def parse_recommendation(text: str) -> Recommendation | None:
    """Find the JSON in the AI's text and check it has the right shape.
    Returns None if anything is wrong."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        return Recommendation.model_validate(json.loads(match.group()))
    except (json.JSONDecodeError, ValidationError) as e:
        log.warning("advisor returned unusable JSON: %s", e)
        return None


def fallback_recommendation(budget: float, label: str) -> Recommendation:
    """Generic ETF portfolio, used only when the AI answer can't be used.
    FIX: it is now marked fallback=True so the UI can tell the user."""
    return Recommendation(
        fallback=True,
        stocks=[
            StockPick(ticker="VOO", name="Vanguard S&P 500 ETF", riskLevel="Medium", allocation=50,
                      reasoning="Low-cost diversified exposure to 500 large US companies"),
            StockPick(ticker="BND", name="Vanguard Total Bond Market ETF", riskLevel="Low", allocation=30,
                      reasoning="Stable income and portfolio diversification"),
            StockPick(ticker="VEA", name="Vanguard FTSE Developed Markets ETF", riskLevel="Medium", allocation=20,
                      reasoning="International diversification across developed markets"),
        ],
        brokers=[
            BrokerPick(name="Fidelity", fees="No account minimums", bestFor="All investor types",
                       advantages=["Zero commission trades", "Excellent research tools", "Wide range of ETFs"]),
            BrokerPick(name="Charles Schwab", fees="No account minimums",
                       bestFor="Beginner and intermediate investors",
                       advantages=["User-friendly platform", "Great customer service", "Commission-free trading"]),
            BrokerPick(name="Interactive Brokers", fees="Low commissions",
                       bestFor="Active and professional traders",
                       advantages=["Competitive pricing", "Advanced tools", "Global market access"]),
        ],
        summary=(
            f"For ${budget:,.0f} with a {label} horizon, a diversified mix of stock and bond ETFs "
            "is a common starting point. (Generic example shown because the AI response could not be used.)"
        ),
    )


# FIX: "def" (not "async def") for the same reason as the chat endpoint.
# response_model makes FastAPI check that we always return the right shape.
@app.post("/api/investment-advisor", response_model=Recommendation)
def investment_advisor(request: InvestmentAdvisorRequest):
    label = timeframe_label(request.timeframe)

    prompt = f"""Provide investment recommendations for:
- Budget: ${request.budget:,.0f}
- Investment timeframe: {request.timeframe} months ({label})

Give 3-5 stocks/ETFs (ticker, name, reasoning, riskLevel = "Low", "Medium" or "High",
allocation as a percentage; allocations must add up to 100) and 3 brokers
(name, advantages list, fees, bestFor).

Respond with JSON only, in exactly this shape:
{{
  "stocks": [{{"ticker": "AAPL", "name": "Apple Inc.", "reasoning": "...", "riskLevel": "Low", "allocation": 25}}],
  "brokers": [{{"name": "...", "advantages": ["..."], "fees": "...", "bestFor": "..."}}],
  "summary": "Overall strategy"
}}"""

    try:
        # FIX: call the model directly. The advisor needs no tools and no chat
        # memory; before, it used the chat agent and shared history by budget.
        response = model.invoke(
            [
                SystemMessage("You are an investment information assistant. Reply with valid JSON only."),
                HumanMessage(prompt),
            ]
        )
    except Exception as e:
        # FIX: a real error response (502) when the AI service itself fails
        log.exception("advisor model call failed")
        raise HTTPException(status_code=502, detail=f"AI service error: {e}")

    text = response.content if isinstance(response.content, str) else str(response.content)
    # Use the AI's answer if it's valid, otherwise the clearly-marked fallback
    return parse_recommendation(text) or fallback_recommendation(request.budget, label)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8888)