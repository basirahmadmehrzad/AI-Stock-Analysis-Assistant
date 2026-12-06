## Setup

You need Python 3.12+, Node 20+ and a free Groq API key from https://console.groq.com.

### Backend

```bash
cd backend
cp .env.example .env      # then put your GROQ_API_KEY inside .env
pip install uv
uv sync
uv run python main.py     # http://localhost:8888
```

### Frontend

```bash
cd frontend
npm install
npm run dev               # http://localhost:3000
```

## Configuration

- `GROQ_API_KEY` (required)
- `GROQ_MODEL` (optional)
- `ALLOWED_ORIGINS` (optional): frontend URLs allowed by CORS, for deployment