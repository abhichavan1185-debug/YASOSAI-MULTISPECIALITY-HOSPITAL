# AI architecture

## Flow
```
User message ─▶ AgentService ─▶ LLM provider ──tool call──▶ ToolRegistry.execute(user, tool, args)
                    ▲                                           │ role check → handler → audit log
                    └────────── tool result (JSON) ◀────────────┘
Final text ─▶ stored as Message(is_ai_generated=True) ─▶ UI shows an "AI-generated" label
```

## Safety controls (implemented and tested)
| Requirement | Implementation |
|---|---|
| No direct DB / SQL from the LLM | The model sees only tool names and JSON schemas; handlers use the Django ORM with fixed queries. |
| Permissions on every tool | `Tool.roles` checked in `ToolRegistry.execute`; the model is only *offered* tools its user may call; denied attempts are audited with `allowed=False`. |
| Never invent data | System prompt forbids it; the offline provider only formats tool output; errors are passed back verbatim. |
| Human confirmation for sensitive actions | `propose_book_appointment` only creates a `PendingAction`. Booking happens in `POST /api/ai/actions/<id>/confirm/`, only by the same user, re-validated with the normal booking rules. |
| No diagnosis / prescribing | System prompt rule; `patient_summary` returns recorded facts and states it is not a diagnosis. (Prompt rules are mitigations, not guarantees — clinical use needs review.) |
| Patient privacy | `patient_summary` limited to admin/doctor/nurse; every use is written to `AIAuditLog` **and** the main `AuditLog`; patients cannot read other patients. |
| Audit logs | `AIAuditLog` rows for every LLM request, tool call, denial, error and confirmation. Admin-readable at `/r/ai_assistant/audit-logs`. |
| Prompt injection | Tool/RAG output is labelled as data in the system prompt; tools cannot change data except via confirmation; input length capped at 2000 chars; chat endpoint throttled. |
| Identify AI content | `Message.is_ai_generated` and a UI badge/notice. |

## Providers
`ProviderFactory.get()` returns:
1. `OpenAICompatibleProvider` when `AI_API_KEY` is set (OpenAI SDK, configurable `AI_BASE_URL`, chat model and embedding model), or
2. `RuleBasedProvider` (offline). It routes by keywords/regex (e.g. a `YH…` patient ID) to the same tools and formats results with `ResultFormatter`. It cannot answer free-form questions — it replies with what it *can* do.

Provider exceptions are caught, audited, and shown to the user as "unavailable".

## RAG
`KnowledgeDocument` (admin-managed policies/SOPs) → `KnowledgeService.index()` splits text into ~900-char overlapping chunks → embeddings via the provider (or the offline `HashingEmbedder` when none/failing) → stored in `KnowledgeChunk.embedding` (JSON). Retrieval embeds the query and ranks chunks by cosine similarity in Python, only against chunks created with the same embedding model.
*Limits:* fine for hundreds–low thousands of chunks. For larger corpora move to `pgvector` (needs the extension installed in PostgreSQL) — the service boundary is `KnowledgeService.search`. The hashing embedder is a lexical approximation, not semantic.

## Tools
See [../ai-engine/documentation/TOOL_CATALOGUE.md](../ai-engine/documentation/TOOL_CATALOGUE.md).

## Untested / caveats
- The OpenAI-compatible path (tool-calling loop against a real model) has **not** been exercised against a live provider in this build; only the offline provider, tool layer, permissions, confirmation and failure handling are covered by tests. Test with your provider and model before relying on it.
- Model behaviour varies; always keep the human-in-the-loop for clinical and financial decisions.
