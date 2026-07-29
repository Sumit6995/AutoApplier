"""Architecture overview for the AI Job Application Agent."""

# Architecture

## Layers

1. **API** (`api/`) — FastAPI routers, JWT dependency injection
2. **Services** (`services/`) — Use-cases (search, match, resume, apply, notify)
3. **Repositories** (`repositories/`) — Persistence abstraction (Repository Pattern)
4. **Models** (`models/`) — SQLAlchemy ORM entities
5. **Schemas** (`schemas/`) — Pydantic request/response contracts
6. **Agents** (`agents/`) — LangGraph orchestration
7. **Automation** (`automation/`) — Playwright apply assistant

## Apply safety state machine

```
READY_TO_APPLY → AWAITING_CONFIRMATION → APPLIED
                      ↑
               CAPTCHA / human review
```

Submit is unreachable unless `confirm_submit=true` after prepare.
