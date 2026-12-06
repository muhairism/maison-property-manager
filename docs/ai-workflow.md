# Local AI request desk

Submitted-version decision: local LLM on this Mac, with n8n for workflows. The later user-authorized cloud extension is documented in [cloud-deployment.md](cloud-deployment.md). No private campus-helpdesk, CCAO or Rally code was copied.

```mermaid
flowchart LR
  U[Manager selects unit and describes issue] --> F[Flask validates input]
  F --> N[n8n production webhook]
  N --> O[Ollama / Qwen2.5 3B]
  O --> V[Flask validates structured output]
  V --> B[Balance/status from SQLite]
  V --> D[Editable request draft]
  D --> C[Manager reviews and submits]
  C --> T[Atomic ticket + audit event]
  T --> Q[Accounts or Maintenance queue]
```

The exported workflow has three nodes: POST webhook, HTTP Request to local Ollama, Respond to Webhook. n8n orchestrates inference; it never receives database credentials or performs ledger writes. The model sees only the issue text and fixed classification prompt, not tenant emails or the portfolio. `maison/ai-config.json` owns model generation settings and the response schema. `maison/assistant.py` owns interpretation and server checks. The model's description is not trusted: the draft preserves the original message. Generated titles are escaped in the browser and editable before submission.

Five allowed actions: create request, show balance, show requests, help, clarify. All unknown actions/categories/priorities, unexpected fields, malformed JSON and oversized responses fail closed with HTTP 503. Each reply is stateless; the interface is an intake assistant, not a general conversational agent. Asking to pay/delete debts cannot change the ledger. Finite tests cannot establish universal prompt-injection resistance; the important boundary is that model output has no write capability.

Payment issues need a current tenant and map to Accounts. Service requests can concern occupied or vacant units and map to Maintenance. These are local staff queues with no external notifications or actual bank/payment transfer. Reporting dates are application configuration, not legal due-date rules.

The model may misunderstand a request. During development, an unconfirmed transfer was mistaken for a status lookup; the prompt was clarified and re-evaluated. The committed small smoke evaluation reports observed cases and latency, including errors if any. It is not a statistically reliable generalization estimate. No financial or housing eligibility decision is delegated to the model.

References: [n8n CLI import/publication](https://docs.n8n.io/hosting/cli-commands/), [Webhook node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/), [Ollama chat API](https://docs.ollama.com/api/chat). Accessed 6 December 2026.
