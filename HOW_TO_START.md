# How to Start - Complete Guide

## Prerequisites

Before starting, ensure you have:

1. Python 3.9 or higher installed
2. PostgreSQL 13 or higher installed and running
3. Terminal/Command Line access
4. Web browser (Chrome or Edge recommended for voice features)

## Step-by-Step Setup

### Step 1: Install Dependencies

Open terminal and navigate to project directory:

```bash
cd /Users/tanamay/Desktop/ai_agents
```

Install Python packages:

```bash
python3 -m pip install -r requirements.txt
```

This installs:
- FastAPI (web framework)
- Uvicorn (ASGI server)
- SQLAlchemy (database ORM)
- Pydantic (data validation)
- PostgreSQL drivers
- Other dependencies

### Step 2: Configure Environment

Check if .env file exists:

```bash
ls -la .env
```

If not exists, create one:

```bash
cat > .env << 'EOF'
# OpenAI Configuration
OPENAI_API_KEY=your_openai_key_here

# Database Configuration
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/ai_receptionist

# Server Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Timeout Configuration (in seconds)
SUPERVISOR_TIMEOUT=3600
EOF
```

Update with your actual values:
- OPENAI_API_KEY: Your OpenAI API key
- DATABASE_URL: Your PostgreSQL connection string
- Password: Replace "your_password" with actual PostgreSQL password

### Step 3: Setup PostgreSQL Database

Create PostgreSQL role and database:

```bash
# Connect to PostgreSQL
psql -d postgres

# In PostgreSQL shell, run:
CREATE ROLE postgres WITH LOGIN PASSWORD 'your_password' SUPERUSER;
CREATE DATABASE ai_receptionist OWNER postgres;
\q
```

Or use the setup script:

```bash
python3 setup_postgres.py
```

This will:
- Create database if not exists
- Initialize schema
- Seed default knowledge base
- Verify connection

### Step 4: Start API Server

In terminal:

```bash
python3 run_api.py
```

Expected output:

```
INFO:     Will watch for changes in these directories: ['/Users/tanamay/Desktop/ai_agents']
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using WatchFiles
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:api:Initializing database...
INFO:api:Database initialized successfully
INFO:     Application startup complete.
```

Server is now running on http://localhost:8000

### Step 5: Verify Installation

Open new terminal window and test:

```bash
# Health check
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy"}

# Check statistics
curl http://localhost:8000/api/statistics

# Expected response:
# {"knowledge_base":{"total_entries":6,...},"help_requests":{...}}
```

If you see JSON responses, installation is successful.

## Using the System

### Option 1: Voice Interface

1. Open browser to: http://localhost:8000/voice

2. Click the microphone button

3. Allow microphone access when browser prompts

4. Speak a question:
   - Known: "What are your hours?"
   - Unknown: "Do you offer gift cards?"

5. AI will respond with voice

6. Check terminal for logs (unknown questions create help requests)

### Option 2: Supervisor Dashboard

1. Open browser to: http://localhost:8000/ui

2. You will see:
   - Pending Help Requests
   - Knowledge Base
   - Statistics
   - Request History

3. To answer a pending request:
   - Click on request to expand
   - Read the question and context
   - Type your answer
   - Click "Submit Answer"

4. The system will:
   - Mark request as resolved
   - Add answer to knowledge base
   - Log follow-up message
   - Future customers get instant answer

### Option 3: API Testing (curl)

Create help request:

```bash
curl -X POST http://localhost:8000/api/help-requests \
  -H "Content-Type: application/json" \
  -d '{
    "question":"Do you offer bridal packages?",
    "caller_phone":"+1-555-TEST",
    "context":"Customer inquiry"
  }'
```

View pending requests:

```bash
curl http://localhost:8000/api/help-requests/pending
```

Submit answer (replace {id} with actual ID):

```bash
curl -X POST http://localhost:8000/api/help-requests/{id}/answer \
  -H "Content-Type: application/json" \
  -d '{
    "answer":"Yes, we offer bridal packages starting at $450.",
    "supervisor_id":"admin"
  }'
```

Search knowledge base:

```bash
curl http://localhost:8000/api/knowledge/search/what%20are%20your%20hours
```

### Option 4: Simulation Script

Run automated simulation:

```bash
python3 simulate_call.py
```

This simulates:
1. Known questions (instant answers)
2. Unknown questions (escalation)
3. Help request creation
4. System workflow

## Understanding Logs

When API server is running, you see different log types:

### INFO Logs (Normal Operations)

```
INFO:     127.0.0.1:53989 - "GET /api/statistics HTTP/1.1" 200 OK
```

These are standard HTTP requests, showing:
- IP address
- Endpoint accessed
- HTTP status code

### WARNING Logs (Supervisor Notifications)

```
WARNING:api:

Request ID: #14
Question: Do you have parking?
Caller: +1-555-DEMO
Name: Demo User
Context: Voice demo call
Created: 2025-10-18 07:39:04
Timeout: 2025-10-18 08:39:04
Action Required: Check UI at http://localhost:8000/ui
```

These appear when:
- Customer asks unknown question
- Help request is created
- Supervisor action needed

### INFO Logs (Knowledge Base Updates)

```
INFO:api:

 Entry ID: #7
 Question: Do you have parking?
 Category: services
 Source: Supervisor (admin)
 Confidence: 1.00
 Future customers will get instant answer!
```

These appear when:
- Supervisor submits answer
- Knowledge base is updated
- System learns new information

### INFO Logs (Customer Follow-up)

```
INFO:api:

To: +1-555-DEMO
Question: Do you have parking?
Answer: Yes, we have free parking in the rear.
```

These appear when:
- Help request is resolved
- Customer would receive SMS (simulated)

## Common Operations

### Starting Fresh

Reset database and start over:

```bash
# Stop API server (Ctrl+C in terminal)

# Drop and recreate database
psql -d postgres -c "DROP DATABASE IF EXISTS ai_receptionist;"
psql -d postgres -c "CREATE DATABASE ai_receptionist OWNER postgres;"

# Reinitialize
python3 setup_postgres.py

# Start server
python3 run_api.py
```

### Viewing Database

Check database contents:

```bash
# Connect to database
psql -U postgres -d ai_receptionist

# View help requests
SELECT id, question, status FROM help_requests ORDER BY id DESC LIMIT 10;

# View knowledge base
SELECT id, question, category FROM knowledge_base ORDER BY id;

# Exit
\q
```

Or use the view script:

```bash
python3 view_database.py
```

### Stopping the Server

In terminal where API server is running:

```
Press Ctrl+C
```

Server will gracefully shutdown:

```
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [12346]
```

## Troubleshooting

### Port Already in Use

If you see:

```
Error: [Errno 48] Address already in use
```

Solution:

```bash
# Find process using port 8000
lsof -ti:8000

# Kill the process (replace PID with actual number)
kill -9 PID

# Or kill all Python processes
pkill -f run_api.py

# Restart server
python3 run_api.py
```

### Database Connection Error

If you see:

```
psycopg2.OperationalError: FATAL: role "postgres" does not exist
```

Solution:

```bash
# Create PostgreSQL role
psql -d postgres -c "CREATE ROLE postgres WITH LOGIN PASSWORD 'your_password' SUPERUSER;"

# Run setup script
python3 setup_postgres.py
```

### Module Not Found Error

If you see:

```
ModuleNotFoundError: No module named 'fastapi'
```

Solution:

```bash
# Reinstall dependencies
python3 -m pip install -r requirements.txt

# Verify installation
python3 -c "import fastapi; print('FastAPI installed')"
```

### Voice UI Not Working

If voice interface shows errors:

1. Ensure API server is running (check http://localhost:8000/health)
2. Use Chrome or Edge browser (best Web Speech API support)
3. Grant microphone permissions when prompted
4. Check browser console for errors (F12)

### No Logs Appearing

If terminal logs not visible:

1. Ensure API server running in foreground (not background)
2. Terminal window is active and focused
3. Scroll down (latest logs at bottom)
4. Expand terminal window (may be cut off)

## Advanced Usage

### Running Background Timeout Handler

In separate terminal:

```bash
python3 run_timeout_handler.py
```

This will:
- Monitor help requests every 5 minutes
- Mark timed-out requests as unresolved
- Clean up stale requests automatically

### Using PostgreSQL Instead of SQLite

Already configured! Just ensure:

1. PostgreSQL is running
2. Database exists
3. DATABASE_URL in .env points to PostgreSQL

### Checking API Documentation

Open browser to:

```
http://localhost:8000/docs
```

This shows interactive API documentation (Swagger UI) where you can:
- View all endpoints
- Test endpoints directly
- See request/response schemas

## Directory Structure Reference

```
ai_agents/
├── api/                    # REST API endpoints
│   └── main.py            # Main application file
│
├── db/                     # Database layer
│   ├── models.py          # Data models
│   └── __init__.py        # DB initialization
│
├── knowledge/              # Knowledge base logic
│   └── service.py         # Search and management
│
├── services/               # Background services
│   └── timeout_handler.py # Timeout monitoring
│
├── ui/                     # Web interfaces
│   ├── index.html         # Supervisor dashboard
│   ├── voice_demo.html    # Voice interface
│   └── static/            # CSS and JavaScript
│
├── config.py              # Configuration
├── requirements.txt       # Dependencies
├── run_api.py            # Start API server
├── setup_postgres.py     # Database setup
└── simulate_call.py      # Testing script
```

## Quick Reference Commands

```bash
# Start API server
python3 run_api.py

# Setup database
python3 setup_postgres.py

# Run simulation
python3 simulate_call.py

# View database
python3 view_database.py

# Check health
curl http://localhost:8000/health

# View statistics
curl http://localhost:8000/api/statistics

# Open dashboard
open http://localhost:8000/ui

# Open voice UI
open http://localhost:8000/voice

# Stop server
Ctrl+C
```

## Next Steps

After successful setup:

1. Try voice interface with different questions
2. Create help requests via API
3. Answer requests in supervisor dashboard
4. Watch knowledge base grow
5. Monitor system statistics
6. Review logs to understand flow

## Support

For issues:
1. Check troubleshooting section
2. Review logs for error messages
3. Verify all prerequisites met
4. Check database connection
5. Ensure port 8000 is available

This system is designed to be simple to start but powerful in capability.

