# System architecture

```mermaid
flowchart TD
  U[Prospect / Sales operator] --> UI[Browser UI: HTML, CSS, JavaScript]
  UI --> API[FastAPI REST API]
  API --> CRM[(SQLite: leads, messages, follow-ups, events)]
  API --> AG[Sales agent orchestration]
  AG --> INT[Intent and sentiment rules]
  AG --> RET[Verified product catalog retrieval]
  AG --> LLM[Optional OpenAI chat completions]
  AG --> POL[Consent, pricing and escalation guardrails]
  API --> BI[Analytics and daily report endpoints]
  BI --> UI
```

## Request lifecycle
1. A prospect is created in the CRM with explicit consent state.
2. A customer message is classified for intent and sentiment.
3. Product candidates are retrieved from the local catalog using query terms and budget.
4. If `OPENAI_API_KEY` is configured, the LLM receives verified catalog facts, conversation history and sales policy. Otherwise a deterministic fallback is used.
5. Opt-out requests bypass the LLM, set consent to false and block follow-up scheduling.
6. The message, latency, intent, sentiment and product recommendation event are persisted.
7. Analytics aggregate funnel, intent, objection, follow-up and performance metrics.

## Trust boundaries
- Product names, prices, features and limitations come from `app/catalog.py`.
- LLM output is not allowed to authorize discounts or override opt-out.
- The demo does not send email, SMS or external messages. Follow-ups are scheduled as CRM records only.
- All customer records should be synthetic or explicitly authorized.
