"""Knowledge base management service."""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from db.models import KnowledgeBase

# Optional Redis caching for production
try:
    from services.redis_cache import cache
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    cache = None


class KnowledgeService:
    """
    Manages the AI's knowledge base with learning capabilities.
    
    Design decisions:
    - Simple keyword-based search (can be extended to semantic search)
    - Confidence scoring for answer quality
    - Usage tracking for analytics
    - Easy to scale to vector embeddings
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def find_answer(self, question: str) -> Optional[KnowledgeBase]:
        """
        Find an answer to a question from the knowledge base.
        
        Current implementation: Simple keyword matching
        Future enhancement: Semantic search with embeddings
        """
        # Clean and prepare search terms
        search_terms = question.lower().strip().split()
        
        # Try exact match first
        exact_match = self.db.query(KnowledgeBase).filter(
            func.lower(KnowledgeBase.question) == question.lower()
        ).first()
        
        if exact_match:
            self._record_usage(exact_match)
            return exact_match
        
        # Try keyword matching (can be improved with fuzzy matching or embeddings)
        if len(search_terms) >= 2:
            # Build OR condition for keyword search
            conditions = [
                KnowledgeBase.question.ilike(f"%{term}%") 
                for term in search_terms if len(term) > 3
            ]
            
            if conditions:
                results = self.db.query(KnowledgeBase).filter(
                    or_(*conditions)
                ).order_by(KnowledgeBase.confidence.desc()).all()
                
                # Simple relevance scoring based on keyword matches
                best_match = None
                best_score = 0
                
                for entry in results:
                    score = sum(
                        1 for term in search_terms 
                        if term.lower() in entry.question.lower()
                    )
                    if score > best_score:
                        best_score = score
                        best_match = entry
                
                if best_match and best_score >= len(search_terms) * 0.5:
                    self._record_usage(best_match)
                    return best_match
        
        return None
    
    def add_knowledge(
        self,
        question: str,
        answer: str,
        category: Optional[str] = None,
        source: str = "supervisor",
        created_by: Optional[str] = None
    ) -> KnowledgeBase:
        """Add new knowledge to the base."""
        entry = KnowledgeBase(
            question=question.strip(),
            answer=answer.strip(),
            category=category,
            source=source,
            created_by=created_by,
            confidence=1.0
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry
    
    def update_knowledge(
        self,
        entry_id: int,
        question: Optional[str] = None,
        answer: Optional[str] = None,
        category: Optional[str] = None,
        confidence: Optional[float] = None
    ) -> Optional[KnowledgeBase]:
        """Update existing knowledge entry."""
        entry = self.db.query(KnowledgeBase).filter(
            KnowledgeBase.id == entry_id
        ).first()
        
        if not entry:
            return None
        
        if question is not None:
            entry.question = question.strip()
        if answer is not None:
            entry.answer = answer.strip()
        if category is not None:
            entry.category = category
        if confidence is not None:
            entry.confidence = max(0.0, min(1.0, confidence))
        
        entry.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(entry)
        return entry
    
    def get_all_knowledge(
        self,
        category: Optional[str] = None,
        min_confidence: float = 0.0
    ) -> List[KnowledgeBase]:
        """Get all knowledge entries, optionally filtered."""
        query = self.db.query(KnowledgeBase).filter(
            KnowledgeBase.confidence >= min_confidence
        )
        
        if category:
            query = query.filter(KnowledgeBase.category == category)
        
        return query.order_by(KnowledgeBase.created_at.desc()).all()
    
    def delete_knowledge(self, entry_id: int) -> bool:
        """Delete a knowledge entry."""
        entry = self.db.query(KnowledgeBase).filter(
            KnowledgeBase.id == entry_id
        ).first()
        
        if not entry:
            return False
        
        self.db.delete(entry)
        self.db.commit()
        return True
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get knowledge base statistics."""
        total = self.db.query(func.count(KnowledgeBase.id)).scalar()
        by_category = self.db.query(
            KnowledgeBase.category,
            func.count(KnowledgeBase.id)
        ).group_by(KnowledgeBase.category).all()
        
        total_usage = self.db.query(
            func.sum(KnowledgeBase.times_used)
        ).scalar() or 0
        
        return {
            "total_entries": total,
            "by_category": dict(by_category),
            "total_usage": total_usage,
            "avg_confidence": self.db.query(
                func.avg(KnowledgeBase.confidence)
            ).scalar() or 0.0
        }
    
    def _record_usage(self, entry: KnowledgeBase):
        """Record that a knowledge entry was used."""
        entry.times_used += 1
        entry.last_used = datetime.utcnow()
        self.db.commit()
    
    def initialize_default_knowledge(self):
        """Initialize with basic salon information."""
        default_knowledge = [
            {
                "question": "What are your hours?",
                "answer": "We're open Monday to Friday 9 AM to 7 PM, Saturday 9 AM to 5 PM, and closed on Sunday.",
                "category": "hours",
                "source": "initial"
            },
            {
                "question": "What services do you offer?",
                "answer": "We offer haircuts, hair coloring, styling, manicures, pedicures, facials, and waxing services.",
                "category": "services",
                "source": "initial"
            },
            {
                "question": "How much does a haircut cost?",
                "answer": "Our haircut prices range from $45 for a basic cut to $75 for a premium styling session.",
                "category": "pricing",
                "source": "initial"
            },
            {
                "question": "Do you take walk-ins?",
                "answer": "Yes, we accept walk-ins based on availability, but we recommend booking an appointment to guarantee your preferred time.",
                "category": "policy",
                "source": "initial"
            },
            {
                "question": "Where are you located?",
                "answer": "We're located at 123 Beauty Lane, Downtown, CA 90210. We have parking available in the rear of the building.",
                "category": "location",
                "source": "initial"
            },
            {
                "question": "What is your cancellation policy?",
                "answer": "We require 24 hours notice for cancellations. Late cancellations may incur a fee.",
                "category": "policy",
                "source": "initial"
            }
        ]
        
        # Check if already initialized
        if self.db.query(KnowledgeBase).count() > 0:
            return
        
        for item in default_knowledge:
            self.add_knowledge(**item)

