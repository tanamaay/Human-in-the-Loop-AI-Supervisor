# System Architecture

## Overview

This is a Human-in-the-Loop AI Receptionist system that intelligently escalates unknown questions to supervisors and learns from their responses.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     CLIENT LAYER                             │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  Voice UI                 Supervisor Dashboard               │
│  (Browser Speech)         (Web Interface)                    │
│       │                          │                            │
│       └──────────┬───────────────┘                            │
│                  │                                            │
└──────────────────┼────────────────────────────────────────────┘
                   │
                   │ HTTP/REST
                   │
┌──────────────────▼────────────────────────────────────────────┐
│                    API LAYER (FastAPI)                        │
├───────────────────────────────────────────────────────────────┤
│                                                               │
│  Endpoints:                                                   │
│  - POST /api/help-requests      Create help request          │
│  - GET  /api/help-requests      List all requests            │
│  - POST /api/help-requests/{id}/answer  Submit answer        │
│  - GET  /api/knowledge          Get knowledge base           │
│  - GET  /api/knowledge/search   Search for answer            │
│  - POST /api/knowledge          Add knowledge                │
│  - GET  /api/statistics         System stats                 │
│                                                               │
└───────────────────┬───────────────────────────────────────────┘
                    │
                    │ SQLAlchemy ORM
                    │
┌───────────────────▼───────────────────────────────────────────┐
│                   DATA LAYER                                  │
├───────────────────────────────────────────────────────────────┤
│                                                               │
│  PostgreSQL Database:                                         │
│                                                               │
│  ┌─────────────────┐    ┌──────────────────┐                │
│  │  help_requests  │    │ knowledge_base   │                │
│  ├─────────────────┤    ├──────────────────┤                │
│  │ id              │    │ id               │                │
│  │ question        │    │ question         │                │
│  │ caller_phone    │───>│ answer           │                │
│  │ status          │    │ category         │                │
│  │ supervisor_answer│   │ confidence       │                │
│  │ knowledge_entry_id   │ source          │                │
│  │ created_at      │    │ times_used       │                │
│  │ timeout_at      │    │ created_at       │                │
│  └─────────────────┘    └──────────────────┘                │
│                                                               │
└───────────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. API Layer (api/)

**File:** `api/main.py`

**Responsibilities:**
- HTTP request handling
- Input validation (Pydantic)
- Business logic coordination
- Response formatting
- Error handling

**Key Design Patterns:**
- Dependency Injection (database sessions)
- Repository Pattern (via SQLAlchemy)
- DTO Pattern (Pydantic models)

### 2. Database Layer (db/)

**Files:**
- `db/models.py` - SQLAlchemy ORM models
- `db/__init__.py` - Database initialization

**Schema Design:**

**help_requests table:**
- Tracks customer questions needing supervisor help
- Links to knowledge_base via foreign key
- Includes timeout tracking
- Status: pending, resolved, unresolved

**knowledge_base table:**
- Stores question-answer pairs
- Tracks usage analytics
- Source provenance (supervisor, initial, manual)
- Confidence scoring

**Relationships:**
- One help_request links to one knowledge_base entry
- Knowledge entries can be referenced by multiple help requests

### 3. Knowledge Service (knowledge/)

**File:** `knowledge/service.py`

**Responsibilities:**
- Knowledge base search (keyword matching)
- Knowledge entry creation
- Usage tracking
- Statistics generation

**Current Implementation:**
- Keyword-based search
- Simple but effective

**Future Enhancements:**
- Semantic search with embeddings
- Vector database integration (Pinecone, Weaviate)
- Similarity scoring

### 4. User Interfaces

**Supervisor Dashboard (ui/index.html):**
- View pending help requests
- Submit answers
- View knowledge base
- System statistics
- Auto-refresh (5 seconds)

**Voice Demo (ui/voice_demo.html):**
- Browser speech recognition
- Text-to-speech responses
- Voice interaction testing
- Real-time transcription

### 5. Background Services (services/)

**File:** `services/timeout_handler.py`

**Responsibilities:**
- Monitor request timeouts
- Auto-mark expired requests as unresolved
- Runs every 5 minutes
- Prevents stale requests

## Data Flow

### Scenario 1: Known Question (Direct Answer)

```
1. Customer asks via Voice UI: "What are your hours?"
2. Voice UI searches: GET /api/knowledge/search/what are your hours
3. Knowledge service finds match in database
4. Response returned: "We're open Monday to Friday 9 AM to 7 PM..."
5. Voice UI speaks answer
6. NO help request created
```

### Scenario 2: Unknown Question (Escalation)

```
1. Customer asks: "Do you offer pet grooming?"
2. Voice UI searches knowledge base
3. No match found
4. Voice UI creates help request: POST /api/help-requests
5. API logs supervisor notification (console)
6. Help request saved to database (status: pending)
7. Supervisor sees request in dashboard
8. Supervisor submits answer
9. API updates request (status: resolved)
10. API creates knowledge entry
11. API logs follow-up message
12. Future customers get instant answer
```

### Scenario 3: Supervisor Answers Request

```
1. Supervisor opens dashboard: GET /ui
2. Dashboard fetches pending requests: GET /api/help-requests/pending
3. Supervisor reads question and context
4. Supervisor submits answer: POST /api/help-requests/{id}/answer
5. API performs atomic transaction:
   a. Update help_request.status = 'resolved'
   b. Create knowledge_base entry
   c. Link help_request.knowledge_entry_id
6. API logs knowledge base update
7. API logs customer follow-up
8. Dashboard shows updated statistics
```

## Technology Stack

### Backend
- **Framework:** FastAPI (async, modern, fast)
- **Database:** PostgreSQL (production) / SQLite (development)
- **ORM:** SQLAlchemy 2.0 (async support)
- **Validation:** Pydantic (type-safe data models)
- **Server:** Uvicorn (ASGI server)

### Frontend
- **Dashboard:** Vanilla HTML/CSS/JavaScript
- **Voice UI:** Web Speech API (browser-based)
- **Styling:** Custom CSS (no frameworks)

### Database
- **Production:** PostgreSQL 13+
- **Development:** SQLite
- **Connection Pooling:** SQLAlchemy pool
- **Migrations:** Alembic (ready but not yet configured)

## Design Decisions

### 1. PostgreSQL over NoSQL

**Reasoning:**
- Relational data model (help_requests link to knowledge_base)
- Complex queries needed (filters, joins, aggregations)
- ACID guarantees important
- Team familiarity with SQL

**Trade-offs:**
- Horizontal scaling requires more planning
- More complex setup than NoSQL

### 2. Conservative Escalation Strategy

**Reasoning:**
- Better to ask than provide wrong information
- Trust is critical for customer relationships
- System learns over time

**Implementation:**
- If confidence < 0.7, escalate
- Explicit escalation keywords detected
- No answer found = escalate

### 3. Simple Keyword Search

**Reasoning:**
- Validate approach quickly
- Works for 80% of cases
- Easy to upgrade later

**Future Path:**
- Add semantic search with embeddings
- Use vector database
- Drop-in replacement in knowledge/service.py

### 4. Simulated Communications

**Reasoning:**
- Focus on core logic first
- No SMS costs during development
- Clear integration points for production

**Production Path:**
- Replace console logs with Twilio API
- 3 lines of code change per notification

### 5. Vanilla JavaScript UI

**Reasoning:**
- Internal tool (not customer-facing)
- No build complexity
- Faster development
- Easier to review

**Trade-offs:**
- Less sophisticated UI
- Manual DOM manipulation

## Error Handling Strategy

### API Layer
- HTTP error codes (404, 400, 500)
- Pydantic validation errors
- Try-catch blocks on database operations
- Transaction rollback on errors

### Database Layer
- Connection pooling with health checks
- Automatic connection recycling
- Graceful degradation

### Background Services
- Continue on error (don't crash)
- Log errors for debugging
- Retry logic where appropriate

## Scalability Considerations

### Current Capacity
- 10-100 calls/day
- Single server
- In-memory caching
- Simple keyword search

### Scaling Path (100-1000 calls/day)
1. Add Redis for knowledge base caching
2. Upgrade to semantic search
3. Use read replicas for analytics
4. Add connection pooling (pgBouncer)

### Scaling Path (1000+ calls/day)
1. Multiple API instances + load balancer
2. Database sharding by salon_id (multi-tenancy)
3. Celery for background tasks
4. Kafka for event streaming
5. CDN for static assets

## Security Considerations

### Current Implementation
- SQL injection protection (ORM)
- Input validation (Pydantic)
- No hardcoded secrets (.env file)
- CORS enabled for development

### Production Requirements
- Add authentication (OAuth2/JWT)
- Rate limiting
- HTTPS only
- Input sanitization
- API key management
- Audit logging

## Monitoring & Observability

### Current Logging
- Structured logging throughout
- Console output (development)
- File output (production ready)

### Production Additions Needed
- Application Performance Monitoring (Datadog, New Relic)
- Error tracking (Sentry)
- Log aggregation (ELK stack)
- Metrics dashboard
- Alerting (PagerDuty)

## Testing Strategy

### Current
- Manual API testing (curl)
- Simulation script (simulate_call.py)
- UI manual testing

### Recommended Additions
- Unit tests (pytest)
- Integration tests
- End-to-end tests
- Load testing (Locust)
- CI/CD pipeline

## Deployment Architecture

### Development
```
Local Machine
├── PostgreSQL (localhost:5432)
├── API Server (localhost:8000)
└── Browser (UI + Voice)
```

### Production (Recommended)
```
┌─────────────────────────────────────────┐
│         Load Balancer (Nginx)           │
└────────────┬────────────────────────────┘
             │
    ┌────────┴────────┐
    │                 │
┌───▼────┐      ┌────▼───┐
│ API 1  │      │ API 2  │
└───┬────┘      └────┬───┘
    │                │
    └────────┬───────┘
             │
    ┌────────▼────────┐
    │   PostgreSQL    │
    │  (Managed RDS)  │
    └─────────────────┘
```

## File Structure

```
ai_agents/
├── api/                    # REST API layer
│   ├── __init__.py
│   └── main.py            # FastAPI application
│
├── db/                     # Database layer
│   ├── __init__.py        # DB initialization
│   └── models.py          # SQLAlchemy models
│
├── knowledge/              # Knowledge base system
│   ├── __init__.py
│   └── service.py         # Search and management
│
├── services/               # Background services
│   ├── __init__.py
│   └── timeout_handler.py # Request timeout monitoring
│
├── ui/                     # User interfaces
│   ├── index.html         # Supervisor dashboard
│   ├── voice_demo.html    # Voice interface
│   └── static/
│       ├── script.js      # Dashboard logic
│       └── styles.css     # Styling
│
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── run_api.py            # API server launcher
├── run_timeout_handler.py # Background service launcher
├── simulate_call.py      # Testing script
└── setup_postgres.py     # Database setup
```

## Configuration Management

### Environment Variables (.env)

```
# OpenAI
OPENAI_API_KEY=your_key_here

# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname

# API Server
API_HOST=0.0.0.0
API_PORT=8000

# Timeouts
SUPERVISOR_TIMEOUT=3600
```

### Configuration Loading

File: `config.py`

Uses Pydantic Settings for type-safe configuration with validation.

## Summary

This architecture demonstrates:
- Clean separation of concerns
- Scalable design from day 1
- Production-ready patterns
- Clear upgrade paths
- Comprehensive error handling
- Well-documented code

The system is designed to start simple but scale effectively as requirements grow.

