# UnifiedDesk

UnifiedDesk is a portfolio-scale omnichannel customer-communication platform. It brings customer conversations from multiple channels into one agent workspace and demonstrates the backend and frontend workflows behind a modern support operation.

> Independent portfolio project. It is not affiliated with or branded as Connexease.

## Product scope

- **Unified inbox:** view customer conversations from multiple channels in one workspace.
- **Live support:** assign conversations to agents and teams, manage status and workload, and exchange messages in real time.
- **Channels:** real Telegram integration and WebChat; simulated WhatsApp and Instagram traffic for demonstrations.
- **Automation:** evaluate rules, apply actions, and record execution logs.
- **AI copilot:** suggest replies, classify intent, estimate sentiment, and summarize conversations. A mock provider keeps the demo usable without an API key.
- **Analytics:** report channel volume, response and resolution times, agent workload, and bot-resolved conversations.

## Agreed technology

| Area | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Persistence | PostgreSQL, SQLAlchemy 2.0 async, Alembic |
| Realtime | WebSockets with an in-process event manager initially |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Frontend state | TanStack Query and Zustand |
| Charts | Recharts |
| Testing | pytest, HTTPX |
| Local infrastructure | Docker Compose |
| AI | Provider interface; mock implementation by default |

## Architecture

Inbound channel messages are parsed by a channel adapter, normalized into the internal message model, persisted, passed through automation and routing, and published to connected inbox clients over WebSockets. Agent replies follow the reverse path through the selected channel adapter.

The initial realtime event manager is deliberately in-process. Its interface will allow a Redis-backed implementation later without making Redis a prerequisite for the first working demo.

## Delivery milestones

1. **Foundation:** repository structure, PostgreSQL, SQLAlchemy models, migrations, seeded demo data, JWT authentication, REST endpoints, and tests.
2. **Realtime inbox:** React three-pane inbox, WebSocket events, and simulated inbound/outbound messages.
3. **Telegram:** real inbound messages and agent replies delivered through the Telegram Bot API.
4. **Routing and automation:** agent assignment strategies, rule evaluation, actions, and execution logs.
5. **AI copilot:** reply suggestions, intent, sentiment, summaries, and human handoff.
6. **Analytics and demo tooling:** operational dashboard and traffic simulator.
7. **Polish:** CI, architecture diagram, screenshots, setup guide, core test coverage, and a concise demo script.

Each milestone must remain runnable and tested before the next one begins.

## Local development

Requirements:
- Python 3.12
- Docker Desktop with Docker Compose
- Node.js LTS (frontend setup is introduced in milestone 2)

1. Clone the repository.
2. Copy .env.example to .env and adjust local values if needed.
3. Start the database with Docker Compose (the Compose configuration is introduced with the database foundation).
4. Create and activate a Python virtual environment.
5. Install backend dependencies:

   python -m pip install -r requirements.txt

6. Run the backend from the backend directory:

   uvicorn app.main:app --reload

7. Open http://127.0.0.1:8000/docs for the API documentation.

## Configuration and secrets

Runtime settings are loaded from environment variables. For local development, the application also reads the repository-root .env file regardless of the current working directory. Never commit .env, real bot tokens, signing keys, or provider API keys.

The sample signing key is for local development only and must be replaced in any deployed environment.

## Engineering principles

- Keep routers thin; put business rules in services.
- Separate persistence concerns from API schemas.
- Use explicit types and validation at system boundaries.
- Keep channel-specific behavior behind adapter interfaces.
- Make external integrations optional for local development and tests.
- Test core behavior independently of network services.
- Prefer readable, explainable implementations over unnecessary abstractions.
