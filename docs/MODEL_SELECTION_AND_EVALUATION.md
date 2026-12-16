# Model selection and evaluation

## Current implementation
| Capability | Implementation | Rationale / trade-off |
|---|---|---|
| Conversation reasoning | Optional OpenAI chat completions (`gpt-4o-mini` default) | Low-latency, cost-conscious general assistant; requires API key and network. |
| No-key operation | Deterministic policy-based fallback | Reliable for the demo and failure recovery; less flexible than a language model. |
| Intent | Transparent keyword classifier | Easy to inspect and test; production should benchmark a trained classifier or LLM classifier. |
| Sentiment | Lightweight lexicon rules | No extra model cost; weak on sarcasm and nuanced language. |
| Retrieval | Keyword/budget ranking over local catalog | No embedding infrastructure needed for three products; replace with embeddings/vector search as catalog grows. |
| STT/TTS | Not implemented | Text-first web demo keeps scope focused; add only if voice is a validated channel. |
| Lead scoring | Explainable additive heuristic | Transparent baseline, not a calibrated conversion probability. |

## Evaluation framework
Track product fact accuracy, intent classification, qualification completeness, objection policy compliance, opt-out compliance, task completion, response latency, model failure recovery, cost per interaction and conversion rate. Label a held-out set of synthetic conversations and calculate precision/recall/F1 for intents. Audit every product/price answer against the catalog.

## Initial automated checks
`pytest -q` validates required intent handling and score bounds. These are smoke tests, not a statistically meaningful benchmark. Record model version, prompt version and test-set version before comparing models.

## Failure handling
An API error or timeout falls back to a catalog-grounded response. The app records the interaction and does not claim an external action succeeded. Opt-out handling is deterministic and does not depend on model availability.
