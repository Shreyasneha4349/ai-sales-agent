# Northstar — AI Sales Agent

An end-to-end demo sales workspace for a fictional B2B SaaS company. It combines a conversational sales assistant, lead CRM, product recommendations, consent-aware follow-up scheduling, and a management dashboard.

## Features

- **Sales conversation:** classify intent and sentiment, ask qualification questions, recommend plans, handle objections, and escalate specialist questions.
- **Grounded product information:** recommendations are drawn from a small, explicit local catalog with prices, features, and limitations.
- **Optional LLM:** set an OpenAI API key to use the Chat Completions API (default model: `gpt-4o-mini`). Without a key, the deterministic fallback keeps the demo usable.
- **Lead CRM:** create and review leads, persist chat history, update sales status, and record consent.
- **Consent guardrail:** opt-out is handled deterministically; follow-up scheduling is blocked for opted-out leads.
- **Analytics:** lead funnel, intent and objection summaries, product recommendations, response latency, estimated model cost, and daily report.
- **Failure handling:** model/API errors fall back to catalog-based responses.

## Tech stack

- Python 3.11+
- FastAPI and Pydantic
- SQLite
- HTML, CSS and vanilla JavaScript
- Optional OpenAI API through HTTPX
- Pytest

## Run locally

1. Clone the repository and enter it:

   ```bash
   git clone https://github.com/Shreyasneha4349/ai-sales-agent.git
   cd ai-sales-agent
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. (Optional) Configure the LLM. Copy `.env.example` to `.env` and add your API key:

   ```env
   OPENAI_API_KEY=your_key_here
   OPENAI_MODEL=gpt-4o-mini
   DATABASE_PATH=./data/sales_agent.db
   ```

   Never commit your `.env` file or expose your API key in screenshots.

5. Start the app:

   ```bash
   uvicorn app.main:app --reload
   ```

6. Open [http://127.0.0.1:8000](http://127.0.0.1:8000). API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Demo data

To insert three synthetic sample leads (only if the database is empty):

```bash
python scripts_seed.py
```

## Tests

```bash
pytest -q
```

Tests cover required intent categories, lead-score bounds, specialist escalation classification, catalog price validity, and the end-to-end opt-out/follow-up guardrail.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/products` | Product catalog |
| POST | `/api/leads` | Create lead |
| GET | `/api/leads` | List leads |
| GET | `/api/leads/{id}` | Lead and conversation history |
| POST | `/api/leads/{id}/messages` | Send a customer message to the agent |
| POST | `/api/leads/{id}/followups` | Schedule a CRM follow-up (no message is sent) |
| PATCH | `/api/leads/{id}/status?status=converted` | Update lead status |
| GET | `/api/analytics` | Dashboard metrics |
| GET | `/api/report/daily` | Daily report and recommended actions |

## Architecture and assignment documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Business problem and solution](docs/BUSINESS_AND_SOLUTION.md)
- [Model selection and evaluation](docs/MODEL_SELECTION_AND_EVALUATION.md)
- [Demo checklist](docs/DEMO_CHECKLIST.md)
- [Sample daily report](docs/SAMPLE_DAILY_REPORT.md)
- [Unit economics](docs/UNIT_ECONOMICS.md)

## Demo scenarios

Use the Sales agent page to try:
- An undecided prospect: "I'm interested but need time to decide."
- Competitor comparison: "How do you compare with HubSpot?"
- Unauthorized discount: "Can you give me a discount?"
- Opt-out: "Please stop messaging me."
- Specialist escalation: ask about SOC 2, contract terms, data residency, or a custom integration.
- Returning customer: reopen the same lead and inspect saved conversation history.
- Model failure: configure an invalid API key and verify the deterministic fallback.

See the demo checklist for the complete walkthrough.

## Important scope and limitations

This is a functional **MVP/demo**, not a production-ready autonomous sales platform.

- The catalog retrieval is keyword/budget ranking, not embedding-based vector RAG.
- Intent and sentiment use simple rules; lead scoring is an explainable heuristic, not a calibrated prediction model.
- STT/TTS and a trained lead-scoring model are not implemented.
- Competitor claims are not retrieved from external sources; the agent avoids guessing.
- Follow-ups are stored as CRM tasks only. No email, SMS, or unsolicited outreach is sent.
- The displayed model cost is a placeholder estimate, not measured provider billing.
- The included tests are smoke tests, not a large benchmark or proof of sales conversion lift.
- The LLM path requires a valid API key and has not been validated with the user's own key.

Use synthetic or explicitly authorized data only. Honor consent and opt-outs.

## Deployment

The FastAPI app can be deployed to a Python-compatible host such as Render. Configure the start command as:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Set `OPENAI_API_KEY` and `OPENAI_MODEL` as host environment variables if using the LLM. The included SQLite database is suitable for a demo; use managed persistent storage or a production database for deployment. No public deployment is included in this repository yet.
