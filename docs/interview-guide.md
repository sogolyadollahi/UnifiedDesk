# UnifiedDesk — Technical Demo & Interview Guide

This guide describes the implementation currently present on `feature/routing-automation`. It distinguishes implemented behavior from deliberate demo limitations.

## 1. Product summary

UnifiedDesk is a portfolio-scale omnichannel customer-support workspace. It demonstrates how inbound customer messages can be normalized into a common conversation model, persisted, processed by routing and automation logic, and surfaced to agents through a React inbox with realtime updates.

It is an independent portfolio project and is not affiliated with Connexease.

## 2. Architecture

```mermaid
flowchart LR
  subgraph Channels
    TG[Telegram Bot API]
    SIM[Inbound simulator]
    OTHER[Demo channel data]
  end
  subgraph Backend[FastAPI backend]
    WH[Webhook / simulator routes]
    AD[Channel adapter + normalization]
    SVC[Conversation / message services]
    AUTO[Automation engine]
    ROUTE[Routing service]
    AI[AI provider interface]
    PUB[In-process realtime manager]
    API[REST API]
  end
  DB[(PostgreSQL)]
  WS[Authenticated WebSocket clients]
  UI[React + TypeScript workspace]
  TG --> WH
  SIM --> WH
  OTHER -. represented in demo data .-> SVC
  WH --> AD --> SVC
  SVC --> DB
  SVC --> AUTO
  AUTO --> ROUTE
  API --> SVC
  API --> AI
  API --> DB
  SVC --> PUB
  AUTO --> DB
  PUB --> WS
  UI <--> API
  UI <--> WS
```

### Request and event flow

1. A Telegram update reaches the secret-validated webhook, or a local demo message reaches the simulator endpoint.
2. The channel-specific input is normalized into the shared message/conversation model.
3. SQLAlchemy persists the customer, conversation, and message records in PostgreSQL.
4. Inbound automation rules are evaluated in execution order; supported actions can add tags, set priority, assign a team, escalate, or send an automatic reply.
5. The backend publishes message/conversation events to connected WebSocket clients.
6. The React inbox refreshes the relevant conversation and renders the new message.
7. Agent replies go through the message REST endpoint. Telegram conversations also send the reply through the Telegram Bot API.

## 3. Technology and responsibilities

| Layer | Implementation | Responsibility |
|---|---|---|
| UI | React 18, TypeScript, Vite | Inbox, automation editor, AI panel, analytics |
| Client state | TanStack Query, Zustand | Server data/cache and authentication state |
| API | FastAPI, Pydantic v2 | HTTP contracts, validation, dependency injection |
| Business logic | Python service modules | Routing, automation, analytics, AI orchestration |
| Persistence | SQLAlchemy async, PostgreSQL, Alembic | Models, queries, schema evolution |
| Realtime | FastAPI WebSockets, in-process manager | Push events to connected clients |
| External channel | Telegram Bot API adapter | Real inbound/outbound Telegram text |
| AI | Provider protocol, mock and Anthropic provider | Provider-independent conversation analysis |
| Quality | pytest, HTTPX, GitHub Actions | Backend tests and frontend type-check/build |

## 4. Five-to-seven-minute product demonstration

Prepare the app, database, demo data, and Telegram connection before the call. Do not spend interview time installing dependencies.

### 0:00–0:40 — Product framing
Say: “UnifiedDesk is a support workspace that consolidates customer conversations into a common model. I focused on the backend workflows behind an omnichannel inbox: message ingestion, persistence, routing, automation, realtime delivery, and agent assistance.”

### 0:40–2:00 — Inbox and realtime flow
- Open an existing conversation.
- Show the customer, channel, status, priority, tags, and message history.
- Use **Simulate inbound** to create a customer message.
- Point out that the simulator uses the same persistence, automation, and event-publication path used by the demo.
- Send an agent reply and show it appear in the thread.
- If the live Telegram bot is stable, show a real Telegram message; otherwise do not risk the demo on external network availability.

### 2:00–3:00 — Routing and automations
- Open Automations.
- Show a keyword rule such as `refund` → add `refund` tag.
- Run its dry-run and explain that dry-run evaluates the match; it does not execute the action.
- Return to Inbox and show the tag applied after a matching inbound message.
- Show the execution log.
- If available, demonstrate least-loaded assignment and explain the round-robin alternative.

### 3:00–4:00 — AI Copilot
- Open a conversation with a few messages.
- Run Copilot.
- Show summary, intent, sentiment, and suggested reply.
- Explain that suggested replies are drafts for agent review; the tool does not send them automatically.
- State clearly which provider is active: the deterministic mock provider or Anthropic if configured.

### 4:00–5:00 — Analytics
- Open Analytics.
- Change the period (7/30/90 days).
- Explain that the dashboard aggregates stored conversation and message records.
- Clarify that current status counts are the current status of conversations created in the selected window, not a historical status snapshot.

### 5:00–6:00 — Engineering choices
Explain:
- Thin routers and service-layer business logic.
- Pydantic schemas as API boundaries.
- Async SQLAlchemy and Alembic for persistence/schema evolution.
- Channel adapter abstraction to isolate provider-specific payloads.
- In-process realtime fan-out as a simple single-process implementation that can later be replaced by Redis.
- Tests and CI to protect core backend behavior and frontend compilation.

Leave time for questions. Stop the demo if a live external dependency becomes unreliable.

## 5. High-value engineering decisions to explain

### Shared conversation model
Each channel is adapted into a common customer/conversation/message representation. This prevents the inbox and automation engine from needing separate logic for each provider.

### Adapter boundary
Telegram-specific parsing and sending are isolated behind the channel adapter. This is the extension point for additional channel providers. WhatsApp and Instagram are not live adapters in the current implementation.

### Automation execution
Rules are ordered and evaluated against explicit triggers. Each matched rule records an execution log. Rule-level commits are used so a later rule failure does not roll back earlier successful rules.

### AI provider abstraction
The application depends on an `AIProvider` protocol rather than directly on one vendor SDK. The mock provider supports local deterministic demos; the Anthropic provider can be selected through configuration. AI output is persisted as conversation intent/sentiment, while the suggested reply remains a human-reviewed draft.

### Realtime trade-off
The connection manager is process-local. It is intentionally simple for a portfolio-scale single API process. In a multi-worker deployment, a shared pub/sub layer (for example Redis) would be required so events published by one worker reach clients connected to another worker.

## 6. Important limitations — be transparent

- Telegram is the implemented live channel. WhatsApp and Instagram currently appear as demo channel data, not live integrations.
- Realtime fan-out is in-process and not horizontally scalable across multiple API workers.
- WebSocket authentication currently passes the JWT in the connection query string. Use WSS, short-lived tokens, and ensure request URLs are not logged.
- WebSocket events are broadcast to all connected users; there is no tenant/team-scoped event authorization yet. This is acceptable only for the current single-workspace demo, not a multi-tenant production system.
- API endpoints require authentication, but fine-grained role-based authorization is not yet consistently enforced. A production system needs explicit permissions for agent, supervisor, and admin operations.
- The development inbound simulator is available only when `DEBUG=true` or `ENABLE_DEMO_TOOLS=true`; keep both disabled in production.
- The default secret key is for local development only. Set a strong, unique `SECRET_KEY` in any deployed environment.
- Telegram delivery and database persistence are not coordinated by a transactional outbox. A provider may accept a message even if the subsequent database transaction fails; production delivery needs an outbox/retry/idempotency design.
- Analytics currently loads the selected period's conversations and related messages into application memory before aggregating. This is appropriate for the demo dataset, but SQL-side aggregation and tenant scoping are needed at larger scale.
- The repository's Docker Compose file currently starts PostgreSQL only. The API and frontend are run locally as separate processes; the whole application is not yet a three-container Compose deployment.
- `agent_unavailable` is a defined automation trigger but is not yet connected to an agent-status event. Do not present it as an active trigger.
- Sentiment-triggered automation depends on a sentiment value already being present; the Copilot analysis can populate it.

## 7. Likely interview questions and concise answers

**Why FastAPI?**  
It provides typed request/response validation, dependency injection, async endpoint support, and automatic OpenAPI documentation. Those features fit an API that handles database and external I/O.

**Why async SQLAlchemy?**  
The API performs database and network I/O. Async sessions allow request handlers to await those operations without blocking the event loop. The trade-off is that session lifecycle and transaction boundaries need deliberate management.

**How do you add another channel?**  
Implement the channel adapter's inbound parsing and outbound send behavior, map provider identity to the shared customer identity, then reuse the existing message persistence, automation, and event flow.

**How do you prevent duplicate webhook messages?**  
The Telegram integration stores provider message identifiers and uses a unique external-message constraint so retried updates can be recognized. For stronger production guarantees, I would add provider update IDs, transactional processing, and durable retry handling.

**Why use WebSockets instead of polling?**  
WebSockets allow the server to push conversation/message events as they occur, avoiding repeated client polling. The current manager is process-local; Redis pub/sub would be the next step for multiple workers.

**What happens if an automation action fails?**  
The current engine rolls back the failed rule's transaction, writes a failed execution log, and continues processing subsequent rules. External side effects still need an outbox/retry strategy for production-grade guarantees.

**How is AI isolated from the rest of the application?**  
The service depends on an `AIProvider` protocol. The factory selects a mock or Anthropic implementation from configuration, while the service owns transcript construction and persistence of analysis results.

**What would you improve first for production?**  
I would add tenant/team-scoped authorization and event delivery, move realtime pub/sub to Redis, enforce secrets/configuration at startup, add a transactional outbox for external sends, and move analytics aggregation into SQL.

**What did you deliberately keep simple?**  
The in-process event manager, deterministic mock AI provider, and local simulator reduce infrastructure and external dependencies so the core workflow can be demonstrated and tested reliably. They are explicit trade-offs, not claims of production-scale completeness.

## 8. Pre-interview verification checklist

- [ ] Pull the latest `feature/routing-automation` branch.
- [ ] Run backend tests: `cd backend; python -m pytest -q`.
- [ ] Build frontend: `cd frontend; npm run build`.
- [ ] Start PostgreSQL and confirm `/health/ready`.
- [ ] Confirm the seeded demo login works.
- [ ] Confirm Inbox, Automations, AI Copilot, and Analytics load.
- [ ] Create or reset demo analytics data if the dashboard is empty.
- [ ] Verify the keyword automation with a matching inbound message.
- [ ] Test one outbound reply.
- [ ] Only test live Telegram if the bot and network are already stable.
- [ ] Close unrelated tabs, set browser zoom to 100%, and prepare the exact conversation you will show.
- [ ] Keep a fallback path: simulator instead of Telegram, mock AI instead of external AI.

## 9. Commands for the local demo

From the repository root:

```powershell
git switch feature/routing-automation
git pull --ff-only
docker compose up -d db
```

Backend terminal:

```powershell
.\.venv\Scripts\Activate.ps1
Set-Location backend
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

Frontend terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API docs are at `http://127.0.0.1:8000/docs`.
