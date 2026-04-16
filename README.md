# SDR Agent 🤖📧

An agentic Sales Development Representative that researches leads, crafts personalised cold emails, and sends them — with a human-in-the-loop review gate before anything leaves your inbox.

## Features

- **Lead profiler** — scrapes company website + news to extract context, pain points, and signals
- **Persona system** — swap between voices (consultant, founder, recruiter…) via YAML config
- **LLM email writer** — crafts a concise, personalised cold email using a structured lead profile
- **Review gate** — preview every email in the terminal before it's sent; approve, edit, or skip
- **Gmail / SMTP dispatch** — sends from your own address via Gmail API or plain SMTP
- **Memory layer** — SQLite log of every lead contacted, with status tracking (sent, replied, skipped)

## Architecture

```
User input (company, role, name)
        │
        ▼
Lead Profiler Agent  ◄── web scraping tools (BeautifulSoup, NewsAPI)
        │
        ▼
Lead Profile (structured JSON)
        │
        ▼
Email Writer Agent  ◄── persona config (YAML)
        │
        ▼
Review Gate (CLI preview → approve / edit / skip)
        │
        ▼
Email Sender (Gmail API / SMTP)
        │
        ▼
Memory / Log (SQLite)
```

## Stack

| Layer | Tool |
|---|---|
| Agent orchestration | LangGraph |
| LLM | Groq (llama-3.3-70b) or Claude |
| Web scraping | BeautifulSoup4 + httpx |
| News context | NewsAPI (free tier) |
| Email dispatch | Gmail API (`google-auth`) or smtplib |
| Memory | SQLite3 (built-in) |
| Config | YAML |
| CLI | Typer |

## Quickstart

```bash
# 1. Clone & install
git clone https://github.com/YOUR_USERNAME/sdr-agent
cd sdr-agent
pip install -r requirements.txt

# 2. Set environment variables
cp .env.example .env
# Fill in GROQ_API_KEY, NEWSAPI_KEY, and Gmail credentials

# 3. Run for a single lead
python main.py --company "Mistral AI" --name "Arthur Mensch" --role "CEO"

# 4. Run for a batch of leads from CSV
python main.py --batch leads.csv
```

## Config

Edit `config/persona.yaml` to switch writing style:

```yaml
persona: senior_consultant   # or: startup_founder, researcher, recruiter
tone: warm_professional
cta: 15min call
max_words: 120
```

## Lead CSV format

```csv
company,name,role,linkedin_hint
Mistral AI,Arthur Mensch,CEO,
Hugging Face,Clem Delangue,CEO,
```

## Memory / log

All sent emails are stored in `memory/sdr_memory.db`. Query with:

```bash
python memory/query.py --status sent
python memory/query.py --status replied
```

## Project structure

```
sdr_agent/
├── main.py                 # CLI entry point
├── graph.py                # LangGraph agent graph
├── agents/
│   ├── lead_profiler.py    # Scraping + LLM summarisation
│   └── email_writer.py     # LLM email generation
├── tools/
│   ├── scraper.py          # Website + news fetching
│   └── sender.py           # Gmail API / SMTP dispatch
├── prompts/
│   ├── profiler_system.txt
│   └── writer_system.txt
├── memory/
│   ├── db.py               # SQLite interface
│   └── query.py            # CLI query helper
├── config/
│   └── persona.yaml        # Writing persona config
├── emails_sent/            # Plain-text archive of sent emails
├── leads.csv               # Example batch input
├── requirements.txt
└── .env.example
```
