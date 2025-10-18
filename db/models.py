"""Database models for the AI Receptionist system."""
from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class RequestStatus(str, Enum):
    """Lifecycle states for help requests."""
    PENDING = "pending"
    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"  # Timeout or rejected
    ESCALATED = "escalated"  # Multiple escalations


class HelpRequest(Base):
    """
    Represents a help request from the AI agent to a human supervisor.
    
    Design decisions:
    - Tracks full lifecycle from creation to resolution
    - Links to original caller for follow-up
    - Maintains conversation context
    - Tracks timing for SLA monitoring
    """
    __tablename__ = "help_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Request metadata
    question = Column(Text, nullable=False, index=True)
    context = Column(Text, nullable=True)  # Full conversation context
    status = Column(String, default=RequestStatus.PENDING, index=True)
    
    # Caller information
    caller_phone = Column(String, nullable=False, index=True)
    caller_name = Column(String, nullable=True)
    call_sid = Column(String, nullable=True, index=True)  # For LiveKit/Twilio tracking
    
    # Response tracking
    supervisor_answer = Column(Text, nullable=True)
    supervisor_id = Column(String, nullable=True)  # Who answered
    
    # Timing information
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)
    timeout_at = Column(DateTime, nullable=True, index=True)
    
    # Follow-up tracking
    followup_sent = Column(DateTime, nullable=True)
    
    # Relationships
    knowledge_entry_id = Column(Integer, ForeignKey("knowledge_base.id"), nullable=True)
    knowledge_entry = relationship("KnowledgeBase", back_populates="help_requests")
    
    def __repr__(self):
        return f"<HelpRequest(id={self.id}, status={self.status}, question={self.question[:50]}...)>"


class KnowledgeBase(Base):
    """
    Stores learned information from supervisor responses.
    
    Design decisions:
    - Question-answer pairs with metadata
    - Tracks confidence based on usage/feedback
    - Maintains source provenance
    - Supports semantic search (can be extended with embeddings)
    """
    __tablename__ = "knowledge_base"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Knowledge content
    question = Column(Text, nullable=False, index=True)
    answer = Column(Text, nullable=False)
    
    # Metadata
    category = Column(String, nullable=True, index=True)  # e.g., "pricing", "hours", "services"
    confidence = Column(Float, default=1.0)  # Can decrease with negative feedback
    
    # Source tracking
    source = Column(String, default="supervisor")  # supervisor, initial, manual
    created_by = Column(String, nullable=True)
    
    # Usage tracking
    times_used = Column(Integer, default=0)
    last_used = Column(DateTime, nullable=True)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    help_requests = relationship("HelpRequest", back_populates="knowledge_entry")
    
    def __repr__(self):
        return f"<KnowledgeBase(id={self.id}, question={self.question[:50]}...)>"


class CallLog(Base):
    """
    Tracks all call interactions for analytics and debugging.
    
    Design decisions:
    - Full audit trail of agent interactions
    - Links to help requests for analysis
    - Supports performance monitoring
    """
    __tablename__ = "call_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Call metadata
    call_sid = Column(String, nullable=False, unique=True, index=True)
    caller_phone = Column(String, nullable=False, index=True)
    caller_name = Column(String, nullable=True)
    
    # Call details
    duration = Column(Integer, nullable=True)  # seconds
    transcript = Column(Text, nullable=True)
    
    # Outcomes
    resolved_by_ai = Column(Integer, default=0)  # Boolean: did AI handle it?
    escalated = Column(Integer, default=0)  # Boolean: was it escalated?
    help_request_id = Column(Integer, ForeignKey("help_requests.id"), nullable=True)
    
    # Timing
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    ended_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<CallLog(id={self.id}, call_sid={self.call_sid})>"

