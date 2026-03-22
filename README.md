# 🔍 IntelliSync — AI Business & Career Intelligence Platform

Two-module AI platform powered by CrewAI with 13 specialised agents.

**Module 1 — Company Analysis:** Market research, competitor mapping, geopolitical risks, SWOT, forecasts.

**Module 2 — Career Intelligence:** Resume audit, live job search, salary data, company culture scores, LinkedIn post generation.

---

## Tech Stack

| Component        | Tool                |
|-----------------|---------------------|
| Agent Framework  | CrewAI              |
| LLM (default)   | GPT-4o Mini         |
| LLM (power)     | GPT-4o              |
| Web Search       | Tavily API          |
| Job Search       | JSearch (RapidAPI)  |
| Resume Parsing   | pdfplumber + python-docx |
| UI               | Streamlit           |
| Python           | 3.12+               |

---

## File Structure

```
intellisync/
├── app.py                  ← Streamlit UI (entry point)
├── config.py               ← All settings, models, tokens, keys
├── engine.py               ← CrewAI agents, tasks, crews
├── utils.py                ← Resume parsing, search, helpers
├── requirements.txt        ← Pinned dependencies
├── .env.example            ← API key template (local)
├── secrets.toml.example    ← API key template (Streamlit Cloud)
├── .gitignore              ← Ignores .env and secrets
└── README.md               ← This file
```

---

## Quick Start (Local)

### 1. Clone & Setup

```bash
git clone https://github.com/yourusername/intellisync.git
cd intellisync
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Keys

```bash
cp .env.example .env
# Edit .env with your actual API keys
```

**Required keys:**
- `OPENAI_API_KEY` — [Get from OpenAI](https://platform.openai.com/api-keys)
- `TAVILY_API_KEY` — [Free tier at Tavily](https://tavily.com)

**Optional but recommended:**
- `JSEARCH_API_KEY` — [Free tier at RapidAPI](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) — gives structured job listings with salary data

### 3. Run

```bash
streamlit run app.py
```

---

## Deploy to Streamlit Cloud

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/intellisync.git
git push -u origin main
```

### 2. Deploy

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Connect your GitHub repo
3. Set **Main file path:** `app.py`
4. Set **Python version:** `3.12`
5. Go to **App Settings → Secrets** and paste your keys:

```toml
OPENAI_API_KEY = "sk-..."
TAVILY_API_KEY = "tvly-..."
JSEARCH_API_KEY = "..."
```

6. Deploy.

---

## Configuration

All tunables are in `config.py`:

| Setting               | Default       | Description                          |
|-----------------------|---------------|--------------------------------------|
| `MODEL_FAST`          | `gpt-4o-mini` | Default model for all agents         |
| `MODEL_POWER`         | `gpt-4o`      | Model for report writer & analyst    |
| `MAX_TOKENS_FAST`     | `1024`        | Token limit for fast agents          |
| `MAX_TOKENS_POWER`    | `2048`        | Token limit for power agents         |
| `TEMPERATURE_FAST`    | `0.25`        | Temperature for fast agents          |
| `TEMPERATURE_POWER`   | `0.40`        | Temperature for power agents         |
| `TAVILY_MAX_RESULTS`  | `5`           | Max web search results               |
| `JSEARCH_MAX_RESULTS` | `15`          | Max job listings                     |
| `AGENT_VERBOSE`       | `False`       | Enable agent debug logging           |

---

## Cost Per Run

| Module   | LLM Calls                     | Estimated Cost |
|----------|-------------------------------|----------------|
| Module 1 | 5× GPT-4o Mini + 1× GPT-4o   | ~$0.004        |
| Module 2 | 8× GPT-4o Mini + 1× GPT-4o   | ~$0.005        |
| Tavily   | Free tier                     | $0.00          |

**~₹0.40 per run**

---

## Architecture

```
User → Streamlit UI → Intake (Q&A)
                         ↓
                    Confirmation
                         ↓
        ┌────────────────┼────────────────┐
        │          CrewAI Pipeline         │
        │                                  │
        │  ┌─────────┐  ┌──────────────┐  │
        │  │Parallel  │  │ Parallel     │  │
        │  │Agents    │→ │ Agents       │  │
        │  └─────────┘  └──────────────┘  │
        │        ↓             ↓           │
        │     ┌──────────────────┐         │
        │     │  Synthesis Agent │         │
        │     └──────────────────┘         │
        │              ↓                   │
        │     ┌──────────────────┐         │
        │     │  Report Writer   │         │
        │     └──────────────────┘         │
        └──────────────┼──────────────────┘
                       ↓
              Structured Report
                       ↓
            Counter Question (1 round)
```

---

## License

MIT
