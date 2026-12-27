# AI engine

The AI agent is implemented inside the Django project so it shares authentication, permissions and the database layer:

| File | Purpose |
|---|---|
| `backend/ai_assistant/agent.py` | Conversation loop, history, tool-calling rounds, confirmation service |
| `backend/ai_assistant/tools.py` | Role-gated tool registry (the only way the LLM touches hospital data) |
| `backend/ai_assistant/llm.py` | Provider abstraction: OpenAI-compatible + offline rule-based fallback |
| `backend/ai_assistant/rag.py` | Chunking, embeddings, cosine retrieval over policy documents |
| `backend/ai_assistant/models.py` | Conversations, messages, audit log, knowledge base, pending actions |

Documentation: [`documentation/TOOL_CATALOGUE.md`](documentation/TOOL_CATALOGUE.md) and [`../docs/AI_ARCHITECTURE.md`](../docs/AI_ARCHITECTURE.md).

Add hospital policies in the UI under *Administration → AI knowledge base* (admin only); they are chunked and embedded automatically.
