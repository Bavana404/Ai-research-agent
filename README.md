# AI Research Agent

An autonomous AI research agent that plans, searches, scrapes, extracts, summarises, and generates structured reports with citations — built from scratch without heavyweight frameworks.

## Features

- **Research Planning** — Decomposes questions into sub-topics via LLM
- **Multi-Query Search** — Generates diverse search queries per plan item
- **Web Scraping** — Extracts clean article text with BeautifulSoup4
- **Information Extraction** — Pulls facts, stats, dates, organisations, and quotes
- **Source Summarisation** — Concise per-source summaries (200 words)
- **Citation Management** — Numbered inline citations and reference lists
- **Report Generation** — Full structured report (8 sections)
- **Dual Interface** — CLI and Streamlit web UI
- **Export** — Markdown, plain text, and JSON download
- **Logging** — Detailed logs saved to `logs/agent.log`

## Architecture

```
User Question
      │
      ▼
  ┌──────────────┐
  │   Planner     │  Decomposes question into sub-topics
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐
  │   Search      │  Generates queries → Tavily API
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐
  │   Scraper     │  Fetches & parses HTML → clean text
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐
  │   Extractor   │  LLM extracts structured facts
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐
  │   Summarizer  │  LLM summarises each source
  └──────┬───────┘
         │
         ▼
  ┌──────────────┐
  │   Reporter    │  Generates 8-section report with citations
  └──────────────┘
```

## Project Structure

```
ai-research-agent/
├── app.py                 # Streamlit web UI
├── cli.py                 # CLI interface
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── README.md
├── data/                  # Runtime data
├── reports/               # Generated reports
├── logs/                  # Application logs
└── src/
    ├── __init__.py
    ├── config.py          # Centralised settings
    ├── models.py          # Pydantic data models
    ├── logger.py          # Logging configuration
    ├── llm.py             # OpenAI API wrapper
    ├── utils.py           # Shared utilities
    ├── planner.py         # Research plan creation
    ├── search.py          # Web search (Tavily)
    ├── scraper.py         # Web scraping (requests + BS4)
    ├── extractor.py       # Information extraction (LLM)
    ├── summarizer.py      # Source summarisation (LLM)
    ├── citations.py       # Citation management
    ├── reporter.py        # Report generation
    └── agent.py           # Main orchestrator
```

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd ai-research-agent

# Create virtual environment
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

## Configuration

1. Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

2. Fill in your API keys:

```
OPENAI_API_KEY=sk-your-key-here
TAVILY_API_KEY=tvly-your-key-here
```

## Running the CLI

```bash
python cli.py
```

Enter your research question when prompted. The agent will run the full pipeline and display a formatted report.

## Running the Streamlit UI

```bash
streamlit run app.py
```

Opens a browser at `http://localhost:8501` with:
- Sidebar for API keys and model configuration
- Main area for question input and report display
- Download buttons for Markdown, plain text, and JSON exports

## Configuration Options

| Setting | Default | Description |
|---------|---------|-------------|
| `MODEL_NAME` | `gpt-4o-mini` | OpenAI model to use |
| `TEMPERATURE` | `0.3` | Sampling temperature |
| `MAX_TOKENS` | `4096` | Max output tokens per LLM call |
| `TOP_RESULTS` | `5` | Search results per query |
| `MAX_ARTICLES` | `10` | Max articles to process |
| `MAX_SUMMARY_LENGTH` | `200` | Max words per summary |
| `REQUEST_TIMEOUT` | `15` | HTTP timeout in seconds |

## Agent Workflow

1. **Receive Question** — User submits a research topic
2. **Plan** — LLM decomposes into 5-8 sub-topics
3. **Search Queries** — LLM generates targeted search queries
4. **Web Search** — Tavily API returns relevant URLs
5. **Scrape** — Fetch and parse HTML from each URL
6. **Extract** — LLM pulls structured facts from each article
7. **Summarise** — LLM creates concise summaries
8. **Citations** — Assign numbered references
9. **Report** — LLM generates 8-section report with inline citations
10. **Save** — Persist as Markdown in `reports/`

## Logging

All activity is logged to `logs/agent.log` with timestamps, log levels, and module names. Console output is INFO-level; file output includes DEBUG-level details.

## Error Handling

The agent gracefully handles:
- Missing API keys
- API rate limits and failures
- Invalid/unreachable URLs
- Empty or non-HTML pages
- LLM response parsing errors

## Future Improvements

- [ ] Research history with SQLite storage
- [ ] Search result ranking and scoring
- [ ] Website credibility scoring
- [ ] Fact confidence scoring
- [ ] BibTeX citation export
- [ ] DOCX export
- [ ] Mermaid workflow diagram generation
- [ ] Light/dark Streamlit theme
- [ ] Duplicate content detection
- [ ] Async scraping for speed

## License

MIT
