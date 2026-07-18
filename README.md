# 🏆 AI-Powered Sports Quiz Generator

A Retrieval-Augmented Generation (RAG) web app that generates factually
grounded multiple-choice sports quizzes by combining:

- **ChromaDB** — a local vector database of historic sports facts
- **DuckDuckGo Search** — live, up-to-date web results (no API key needed)
- **Google Gemini API (free tier)** — writes the quiz using only the retrieved context

## Project Structure

```
sports-quiz-agent/
│
├── .env                  # Your real API keys (create this yourself, git-ignored)
├── .env.example           # Template showing which keys are needed
├── .gitignore
├── requirements.txt        # Python dependencies
├── README.md               # This file
│
├── data/
│   └── sports_facts.json  # Local historic knowledge base (raw facts)
│
├── chroma_db/              # Auto-created by ChromaDB to store vectors (not committed)
│
├── src/
│   ├── __init__.py
│   ├── config.py           # Loads API keys and defines shared paths
│   ├── database.py         # ChromaDB insert & query logic
│   ├── search.py            # DuckDuckGo live web search
│   └── generator.py         # Combines context, builds prompt, calls the LLM
│
└── app.py                   # Streamlit UI — coordinates everything
```

## Setup

### 1. Prerequisites

- Python 3.9, 3.10, or 3.11 (avoid 3.12+ — some ChromaDB dependencies compile
  most reliably on these versions)
- A free Google Gemini API key ([aistudio.google.com/apikey](https://aistudio.google.com/apikey))

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure your API key

Copy the example env file and fill in your key:

```bash
cp .env.example .env
```

Get a free key at **https://aistudio.google.com/apikey** (sign in with a
Google account, click "Create API key" — no payment method required for the
free tier).

Then edit `.env`:

```
GEMINI_API_KEY=AIza...your-real-key...
```

**Never commit your `.env` file.** It's already listed in `.gitignore`.

### 5. Run the app

```bash
streamlit run app.py
```

Streamlit will open the app in your browser (usually `http://localhost:8501`).
On first launch, it automatically creates and populates the local
`chroma_db/` folder from `data/sports_facts.json`.

## How It Works

1. You pick a **sport** and **difficulty** in the sidebar.
2. The app queries **ChromaDB** for relevant historic facts (filtered by sport).
3. The app searches **DuckDuckGo** for recent news about that sport.
4. Both results are merged into a single "grounded context" block.
5. That context is sent to Gemini with strict instructions: *only use these
   facts, respond in JSON* (enforced via Gemini's structured output schema).
6. The app parses the structured JSON response and renders each question
   with selectable answers, instant feedback, and an explanation.
7. An expandable "Inspect Ground Truth" panel lets you audit exactly which
   facts were used to generate the quiz.

## Adding More Facts

Edit `data/sports_facts.json` and add more entries in this format:

```json
{
  "sport": "Tennis",
  "fact": "The first Wimbledon Championship was held in 1877."
}
```

Then delete the `chroma_db/` folder (so it repopulates from the updated
JSON) and restart the app. Also add the new sport name to the
`selectbox` options list in `app.py`.

## Troubleshooting

**`sqlite3` version errors on Windows/Linux (ChromaDB):**
```bash
pip install pysqlite3-binary
```
Then add these lines to the very top of `src/database.py`:
```python
__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
```

**API key exposure:** Never hardcode your key in source files. If you
accidentally push a key to GitHub, delete/regenerate it immediately at
https://aistudio.google.com/apikey.

**Parsing failures:** This project uses Gemini's structured output mode
(`response_mime_type="application/json"` + `response_schema`) specifically
to avoid the fragile text-parsing issues that come from asking the model to
follow a free-text template. If you switch to a provider without structured
output support, you'll need to add a more defensive text parser.

**Gemini free-tier rate limits:** The free tier has a limited number of
requests per minute/day. If you generate quizzes rapidly and hit a rate
limit, the app will surface the error message from Gemini — just wait a
minute and try again.

**DuckDuckGo search errors/rate limits:** The `search.py` module already
catches search failures gracefully and falls back to a placeholder message
so quiz generation doesn't crash if the web search is temporarily unavailable.
