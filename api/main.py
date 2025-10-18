"""FastAPI backend for AI Receptionist system."""
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from config import settings
from db import get_db, init_db
from db.models import HelpRequest, KnowledgeBase, RequestStatus, CallLog
from knowledge.service import KnowledgeService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

# Initialize FastAPI
app = FastAPI(
    title="AI Receptionist API",
    description="Human-in-the-loop system for AI agents",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models for API
class HelpRequestCreate(BaseModel):
    question: str
    context: Optional[str] = None
    caller_phone: str
    caller_name: Optional[str] = None
    call_sid: Optional[str] = None


class HelpRequestResponse(BaseModel):
    id: int
    question: str
    context: Optional[str]
    status: str
    caller_phone: str
    caller_name: Optional[str]
    supervisor_answer: Optional[str]
    supervisor_id: Optional[str]
    created_at: datetime
    resolved_at: Optional[datetime]
    timeout_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class SupervisorAnswerSubmit(BaseModel):
    answer: str
    supervisor_id: str


class KnowledgeCreate(BaseModel):
    question: str
    answer: str
    category: Optional[str] = None
    source: str = "manual"


class KnowledgeUpdate(BaseModel):
    question: Optional[str] = None
    answer: Optional[str] = None
    category: Optional[str] = None
    confidence: Optional[float] = None


class KnowledgeResponse(BaseModel):
    id: int
    question: str
    answer: str
    category: Optional[str]
    confidence: float
    source: str
    times_used: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Initialize database on startup
@app.on_event("startup")
async def startup():
    """Initialize database and seed with default knowledge."""
    logger.info("Initializing database...")
    init_db()
    
    # Initialize default knowledge
    db = next(get_db())
    knowledge_service = KnowledgeService(db)
    knowledge_service.initialize_default_knowledge()
    logger.info("Database initialized successfully")


# Health check
@app.get("/")
async def root():
    return {
        "service": "AI Receptionist API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# Help Request endpoints
@app.get("/api/help-requests", response_model=List[HelpRequestResponse])
async def get_help_requests(
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all help requests, optionally filtered by status."""
    query = db.query(HelpRequest)
    
    if status:
        query = query.filter(HelpRequest.status == status)
    
    requests = query.order_by(HelpRequest.created_at.desc()).limit(limit).all()
    return requests


@app.get("/api/help-requests/pending", response_model=List[HelpRequestResponse])
async def get_pending_requests(db: Session = Depends(get_db)):
    """Get all pending help requests."""
    requests = db.query(HelpRequest).filter(
        HelpRequest.status == RequestStatus.PENDING
    ).order_by(HelpRequest.created_at.asc()).all()
    return requests


@app.get("/api/help-requests/{request_id}", response_model=HelpRequestResponse)
async def get_help_request(request_id: int, db: Session = Depends(get_db)):
    """Get a specific help request."""
    request = db.query(HelpRequest).filter(HelpRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Help request not found")
    return request


@app.post("/api/help-requests", response_model=HelpRequestResponse)
async def create_help_request(
    request: HelpRequestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Create a new help request (called by AI agent)."""
    timeout_at = datetime.utcnow() + timedelta(seconds=settings.supervisor_timeout)
    
    help_request = HelpRequest(
        question=request.question,
        context=request.context,
        caller_phone=request.caller_phone,
        caller_name=request.caller_name,
        call_sid=request.call_sid,
        status=RequestStatus.PENDING,
        timeout_at=timeout_at
    )
    
    db.add(help_request)
    db.commit()
    db.refresh(help_request)
    
    # Log supervisor notification with formatted output
    logger.warning(f"""

Request ID: #{help_request.id:<44} 
Question: {help_request.question[:47]:<47} 
Caller: {help_request.caller_phone:<50} 
Name: {(help_request.caller_name or 'N/A')[:52]:<52} 
Context: {(help_request.context or 'N/A')[:49]:<49} 
Created: {help_request.created_at.strftime('%Y-%m-%d %H:%M:%S'):<50} 
Timeout: {timeout_at.strftime('%Y-%m-%d %H:%M:%S'):<50} 
Action Required: Check UI at http://localhost:8000/ui 

    """)
    
    # Schedule timeout check
    background_tasks.add_task(schedule_timeout_check, help_request.id, timeout_at)
    
    return help_request


@app.post("/api/help-requests/{request_id}/answer")
async def answer_help_request(
    request_id: int,
    answer_data: SupervisorAnswerSubmit,
    db: Session = Depends(get_db)
):
    """Submit answer to a help request (called by supervisor)."""
    help_request = db.query(HelpRequest).filter(
        HelpRequest.id == request_id
    ).first()
    
    if not help_request:
        raise HTTPException(status_code=404, detail="Help request not found")
    
    if help_request.status != RequestStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail=f"Request is already {help_request.status}"
        )
    
    # Update request
    help_request.status = RequestStatus.RESOLVED
    help_request.supervisor_answer = answer_data.answer
    help_request.supervisor_id = answer_data.supervisor_id
    help_request.resolved_at = datetime.utcnow()
    
    # Add to knowledge base
    knowledge_service = KnowledgeService(db)
    knowledge_entry = knowledge_service.add_knowledge(
        question=help_request.question,
        answer=answer_data.answer,
        source="supervisor",
        created_by=answer_data.supervisor_id
    )
    
    help_request.knowledge_entry_id = knowledge_entry.id
    db.commit()
    
    # Log knowledge base update
    logger.info(f"""

 Entry ID: #{knowledge_entry.id:<49} 
 Question: {knowledge_entry.question[:47]:<47} 
 Category: {(knowledge_entry.category or 'general')[:49]:<49} 
 Source: Supervisor ({answer_data.supervisor_id})         
 Confidence: {knowledge_entry.confidence:<46.2f} 
 Future customers will get instant answer!             
    """)
    
    # Send follow-up to caller (simulated)
    logger.info(f"""

To: {help_request.caller_phone:52} ║
Question: {help_request.question[:46]:46} ║
Answer: {answer_data.answer[:48]:48} ║

    """)
    
    help_request.followup_sent = datetime.utcnow()
    db.commit()
    
    return {
        "status": "success",
        "message": "Answer submitted and customer notified",
        "request_id": request_id,
        "knowledge_entry_id": knowledge_entry.id
    }


@app.post("/api/help-requests/{request_id}/unresolved")
async def mark_unresolved(request_id: int, db: Session = Depends(get_db)):
    """Mark a help request as unresolved (timeout or unable to answer)."""
    help_request = db.query(HelpRequest).filter(
        HelpRequest.id == request_id
    ).first()
    
    if not help_request:
        raise HTTPException(status_code=404, detail="Help request not found")
    
    help_request.status = RequestStatus.UNRESOLVED
    help_request.resolved_at = datetime.utcnow()
    db.commit()
    
    return {"status": "success", "message": "Request marked as unresolved"}


# Knowledge Base endpoints
@app.get("/api/knowledge", response_model=List[KnowledgeResponse])
async def get_knowledge(
    category: Optional[str] = None,
    min_confidence: float = 0.0,
    db: Session = Depends(get_db)
):
    """Get all knowledge entries."""
    knowledge_service = KnowledgeService(db)
    entries = knowledge_service.get_all_knowledge(category, min_confidence)
    return entries


@app.get("/api/knowledge/{entry_id}", response_model=KnowledgeResponse)
async def get_knowledge_entry(entry_id: int, db: Session = Depends(get_db)):
    """Get a specific knowledge entry."""
    entry = db.query(KnowledgeBase).filter(KnowledgeBase.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Knowledge entry not found")
    return entry


@app.post("/api/knowledge", response_model=KnowledgeResponse)
async def create_knowledge(
    knowledge: KnowledgeCreate,
    db: Session = Depends(get_db)
):
    """Create a new knowledge entry."""
    knowledge_service = KnowledgeService(db)
    entry = knowledge_service.add_knowledge(
        question=knowledge.question,
        answer=knowledge.answer,
        category=knowledge.category,
        source=knowledge.source
    )
    return entry


@app.put("/api/knowledge/{entry_id}", response_model=KnowledgeResponse)
async def update_knowledge(
    entry_id: int,
    knowledge: KnowledgeUpdate,
    db: Session = Depends(get_db)
):
    """Update a knowledge entry."""
    knowledge_service = KnowledgeService(db)
    entry = knowledge_service.update_knowledge(
        entry_id=entry_id,
        question=knowledge.question,
        answer=knowledge.answer,
        category=knowledge.category,
        confidence=knowledge.confidence
    )
    
    if not entry:
        raise HTTPException(status_code=404, detail="Knowledge entry not found")
    
    return entry


@app.delete("/api/knowledge/{entry_id}")
async def delete_knowledge(entry_id: int, db: Session = Depends(get_db)):
    """Delete a knowledge entry."""
    knowledge_service = KnowledgeService(db)
    success = knowledge_service.delete_knowledge(entry_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Knowledge entry not found")
    
    return {"status": "success", "message": "Knowledge entry deleted"}


@app.get("/api/knowledge/search/{query}")
async def search_knowledge(query: str, db: Session = Depends(get_db)):
    """Search for an answer in the knowledge base."""
    knowledge_service = KnowledgeService(db)
    result = knowledge_service.find_answer(query)
    
    if not result:
        return {"found": False, "message": "No answer found"}
    
    return {
        "found": True,
        "entry": KnowledgeResponse.from_orm(result)
    }


@app.get("/api/statistics")
async def get_statistics(db: Session = Depends(get_db)):
    """Get system statistics."""
    knowledge_service = KnowledgeService(db)
    kb_stats = knowledge_service.get_statistics()
    
    # Request statistics
    total_requests = db.query(HelpRequest).count()
    pending_requests = db.query(HelpRequest).filter(
        HelpRequest.status == RequestStatus.PENDING
    ).count()
    resolved_requests = db.query(HelpRequest).filter(
        HelpRequest.status == RequestStatus.RESOLVED
    ).count()
    
    # Calculate average resolution time
    resolved = db.query(HelpRequest).filter(
        HelpRequest.status == RequestStatus.RESOLVED,
        HelpRequest.resolved_at.isnot(None)
    ).all()
    
    if resolved:
        resolution_times = [
            (r.resolved_at - r.created_at).total_seconds()
            for r in resolved
        ]
        avg_resolution_time = sum(resolution_times) / len(resolution_times)
    else:
        avg_resolution_time = 0
    
    return {
        "knowledge_base": kb_stats,
        "help_requests": {
            "total": total_requests,
            "pending": pending_requests,
            "resolved": resolved_requests,
            "unresolved": total_requests - pending_requests - resolved_requests,
            "avg_resolution_time_seconds": avg_resolution_time
        }
    }


async def schedule_timeout_check(request_id: int, timeout_at: datetime):
    """Background task to check for request timeout."""
    # In a production system, use Celery or similar
    # For now, this is a placeholder
    pass


# Serve static files (UI)
try:
    app.mount("/static", StaticFiles(directory="ui/static"), name="static")
    
    @app.get("/ui")
    async def serve_ui():
        """Serve the supervisor UI."""
        return FileResponse("ui/index.html")
    
    @app.get("/voice")
    async def serve_voice_demo():
        """Serve the voice demo UI."""
        return FileResponse("ui/voice_demo.html")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )

