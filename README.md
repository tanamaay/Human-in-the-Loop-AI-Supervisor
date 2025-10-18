# AI Receptionist - Human-in-the-Loop System

A production-ready AI receptionist system that intelligently escalates unknown questions to human supervisors and learns from their responses.

## Quick Start

### Prerequisites
- Python 3.9+
- PostgreSQL 13+
- OpenAI API key

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Setup database
python3 setup_postgres.py

# Start API server
python3 run_api.py
```

### Access

- Voice Interface: http://localhost:8000/voice
- Supervisor Dashboard: http://localhost:8000/ui
- API Documentation: http://localhost:8000/docs

## How It Works

### When Customer Asks Known Question

```
Customer: "What are your hours?"
AI: Searches knowledge base
AI: "We're open Monday to Friday 9 AM to 7 PM..."
(Instant answer - no escalation)
```

### When Customer Asks Unknown Question

```
Customer: "Do you offer bridal packages?"
AI: Searches knowledge base
AI: No answer found
AI: "Let me check with my supervisor and get back to you"
System: Creates help request
System: Notifies supervisor (console log)
Supervisor: Answers via dashboard
System: Updates knowledge base
System: Sends follow-up to customer
(Future customers get instant answer)
```

## Architecture

```
Voice UI / Dashboard
        |
        | HTTP/REST
        |
    API Layer (FastAPI)
        |
        | SQLAlchemy ORM  
        |
    Database (PostgreSQL)
    ├── help_requests
    └── knowledge_base
```

## Core Components

### API Layer (api/)
- REST endpoints for requests and knowledge
- Input validation with Pydantic
- Error handling and logging
- Background task scheduling

### Database Layer (db/)
- PostgreSQL with SQLAlchemy ORM
- help_requests: tracks escalations
- knowledge_base: stores learned Q&A pairs
- Foreign key relationships for data integrity

### Knowledge Service (knowledge/)
- Keyword-based search (upgradeable to semantic)
- Automatic learning from supervisor answers
- Usage tracking and analytics

### AI Agent (agent/)
- Conservative escalation strategy
- Never guesses or hallucinates
- Professional customer communication
- Supervisor notifications

### Background Services (services/)
- Automatic timeout monitoring
- Marks expired requests as unresolved
- Runs every 5 minutes

### User Interfaces (ui/)
- Supervisor dashboard for managing requests
- Voice demo using Web Speech API
- Auto-refresh and real-time updates

## Key Features

### Smart Escalation
- AI only answers when confident
- Escalates uncertain questions
- Maintains customer trust

### Automatic Learning
- Supervisor answers become knowledge entries
- System improves with each escalation
- No manual knowledge base updates needed

### Request Lifecycle
- Pending (awaiting supervisor)
- Resolved (supervisor answered)
- Unresolved (timeout or unable to answer)

### Simulated Communications
- Console logs for supervisor notifications
- Console logs for customer follow-ups
- Clear integration path for real SMS (Twilio)

## API Endpoints

### Help Requests
```
POST   /api/help-requests              Create new request
GET    /api/help-requests              List all requests
GET    /api/help-requests/pending      List pending only
POST   /api/help-requests/{id}/answer  Submit answer
```

### Knowledge Base
```
GET    /api/knowledge                  List all knowledge
POST   /api/knowledge                  Add knowledge
GET    /api/knowledge/search/{query}   Search for answer
PUT    /api/knowledge/{id}             Update entry
DELETE /api/knowledge/{id}             Delete entry
```

### System
```
GET    /health                         Health check
GET    /api/statistics                 System statistics
```

## Testing

### Automated Simulation
```bash
python3 simulate_call.py
```

This runs through scenarios:
- Known questions (instant answers)
- Unknown questions (escalation)
- Help request creation

### Manual API Testing
```bash
# Search knowledge
curl http://localhost:8000/api/knowledge/search/what%20are%20your%20hours

# Create help request
curl -X POST http://localhost:8000/api/help-requests \
  -H "Content-Type: application/json" \
  -d '{
    "question":"Do you offer bridal packages?",
    "caller_phone":"+1-555-TEST",
    "context":"Customer inquiry"
  }'

# View pending requests
curl http://localhost:8000/api/help-requests/pending
```

### UI Testing
1. Open http://localhost:8000/ui
2. View pending requests
3. Submit answers
4. Verify knowledge base updates

### Voice Testing
1. Open http://localhost:8000/voice
2. Click microphone
3. Ask questions
4. Hear AI responses

## Configuration

Create .env file:

```bash
# Required
OPENAI_API_KEY=your_openai_key_here

# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/ai_receptionist

# Server
API_HOST=0.0.0.0
API_PORT=8000

# Timeout (seconds)
SUPERVISOR_TIMEOUT=3600
```

## Database Schema

### help_requests
- Tracks customer questions needing supervisor help
- Links to knowledge_base via foreign key
- Includes timeout tracking
- Status: pending, resolved, unresolved

### knowledge_base
- Stores question-answer pairs
- Tracks usage and confidence
- Source attribution (supervisor, initial, manual)
- Searchable by keywords

## Logging

Console logs show:

### Supervisor Notification
```
WARNING:api:
SUPERVISOR NOTIFICATION
Request ID: 14
Question: Do you have parking?
Caller: +1-555-DEMO
Time: 2025-10-18 07:39:04
```

### Knowledge Base Update
```
INFO:api:
KNOWLEDGE BASE UPDATED
Entry ID: 7
Question: Do you have parking?
Source: Supervisor (admin)
```

### Customer Follow-up
```
INFO:api:
FOLLOW-UP MESSAGE
To: +1-555-DEMO
Question: Do you have parking?
Answer: Yes, free parking available.
```

## Scalability

### Current (10-100 calls/day)
- Single PostgreSQL instance
- Keyword search
- In-memory processing

### Path to 1000+ calls/day
1. Redis caching for hot data
2. Semantic search with embeddings
3. Read replicas for analytics
4. Multiple API instances
5. Celery for background tasks

## Design Decisions

### PostgreSQL over NoSQL
- Relational data (help_requests link to knowledge_base)
- Complex queries needed
- ACID guarantees important

### Conservative Escalation
- Better to ask than guess
- Maintains customer trust
- Provides training data

### Automatic Learning
- Zero manual effort
- System improves over time
- Consistent answers

### Simulated Communications
- Focus on core logic
- No SMS costs in development
- Easy to swap for Twilio

## Production Readiness

### Implemented
- Comprehensive error handling
- Input validation
- SQL injection protection
- Configuration management
- Structured logging
- Type hints throughout
- Database connection pooling

### Needed for Production
- Authentication (OAuth2)
- Real SMS (Twilio)
- Monitoring (Sentry)
- Rate limiting
- HTTPS/SSL
- CI/CD pipeline

## File Structure

```
ai_agents/
├── api/                    REST API layer
│   └── main.py
├── db/                     Database models
│   ├── models.py
│   └── __init__.py
├── knowledge/              Knowledge base logic
│   └── service.py
├── agent/                  AI agent
│   └── livekit_agent.py
├── services/               Background services
│   └── timeout_handler.py
├── ui/                     User interfaces
│   ├── index.html
│   ├── voice_demo.html
│   └── static/
├── config.py               Configuration
├── requirements.txt        Dependencies
├── run_api.py             Server launcher
├── setup_postgres.py      Database setup
└── simulate_call.py       Testing script
```

## Documentation

- **ARCHITECTURE.md** - System architecture and design patterns
- **HOW_TO_START.md** - Complete setup guide with troubleshooting
- **PROJECT_SUMMARY.md** - Project overview and features

## Requirements Checklist

- [x] AI agent receives calls
- [x] Responds if knows answer
- [x] Triggers help request if doesn't know
- [x] Simulated communications (console logs)
- [x] Code quality and architecture
- [x] Runs reliably without supervision
- [x] Error handling
- [x] Database design
- [x] Supervisor interface
- [x] Automatic knowledge updates

## License

This project is built as a technical assessment demonstration.

