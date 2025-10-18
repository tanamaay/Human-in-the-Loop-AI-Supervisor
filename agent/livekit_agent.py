"""LiveKit AI Agent for salon receptionist."""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from livekit import rtc
from livekit.agents import AutoSubscribe, JobContext, WorkerOptions, cli, llm, voice_assistant
from livekit.plugins import openai, silero
from sqlalchemy.orm import Session

from config import settings
from db import SessionLocal
from db.models import HelpRequest, CallLog, RequestStatus
from knowledge.service import KnowledgeService

logger = logging.getLogger("salon-agent")
logger.setLevel(logging.INFO)


class SalonReceptionist:
    """
    AI Receptionist for a salon with human-in-the-loop escalation.
    
    Design decisions:
    - Tries to answer from knowledge base first
    - Escalates gracefully when uncertain
    - Tracks all interactions for learning
    - Maintains conversation context
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.knowledge_service = KnowledgeService(db)
        self.current_call_sid: Optional[str] = None
        self.current_caller_phone: Optional[str] = None
        self.conversation_context: list = []
        
    def get_system_prompt(self) -> str:
        """
        Generate system prompt with current knowledge base.
        
        This prompt instructs the AI on how to behave and when to escalate.
        """
        knowledge_entries = self.knowledge_service.get_all_knowledge(min_confidence=0.7)
        
        knowledge_text = "\n".join([
            f"Q: {entry.question}\nA: {entry.answer}"
            for entry in knowledge_entries
        ])
        
        prompt = f"""You are a professional receptionist for "Glamour Salon", a high-end beauty salon.

YOUR KNOWLEDGE BASE:
{knowledge_text}

YOUR RESPONSIBILITIES:
1. Greet callers warmly and professionally
2. Answer questions using ONLY the information in your knowledge base
3. Help schedule appointments (note: you can only provide available times, you cannot actually book them yet)
4. If you don't know something with certainty, IMMEDIATELY escalate to a supervisor

CRITICAL RULES:
- NEVER guess or make up information
- If a question is not clearly covered in your knowledge base, say: "That's a great question. Let me check with my supervisor and get back to you with the accurate information. May I have your phone number?"
- Always be polite, professional, and empathetic
- Keep responses concise but friendly
- If the caller seems frustrated, offer to have a supervisor call them back immediately

ESCALATION PHRASES TO WATCH FOR:
- Questions about specific products not in your knowledge
- Requests for exceptions to policies
- Complaints or complex issues
- Pricing for services not listed
- Anything you're uncertain about

Remember: It's better to escalate than to provide incorrect information. Our reputation depends on accuracy."""

        return prompt
    
    async def should_escalate(self, question: str) -> bool:
        """
        Determine if a question should be escalated to a human.
        
        Design decision: Conservative approach - escalate when uncertain.
        """
        # Try to find answer in knowledge base
        answer = self.knowledge_service.find_answer(question)
        
        if answer and answer.confidence > 0.7:
            return False
        
        # Check for explicit escalation keywords
        escalation_keywords = [
            "complaint", "manager", "supervisor", "problem", "issue",
            "unhappy", "disappointed", "refund", "exception"
        ]
        
        question_lower = question.lower()
        if any(keyword in question_lower for keyword in escalation_keywords):
            return True
        
        # If no good answer found, escalate
        return answer is None
    
    async def create_help_request(
        self,
        question: str,
        caller_phone: str,
        context: str
    ) -> HelpRequest:
        """Create a help request for supervisor intervention."""
        timeout_at = datetime.utcnow() + timedelta(seconds=settings.supervisor_timeout)
        
        help_request = HelpRequest(
            question=question,
            context=context,
            status=RequestStatus.PENDING,
            caller_phone=caller_phone,
            call_sid=self.current_call_sid,
            timeout_at=timeout_at
        )
        
        
        self.db.add(help_request)
        self.db.commit()
        self.db.refresh(help_request)
        
        logger.info(f"Created help request #{help_request.id} for question: {question}")
        
        # Simulate supervisor notification
        await self._notify_supervisor(help_request)
        
        return help_request
    
    async def _notify_supervisor(self, help_request: HelpRequest):
        """
        Notify supervisor of new help request.
        
        In production, this would send an SMS/email/Slack message.
        For now, we log it and it will appear in the supervisor UI.
        """
        logger.warning(f"""
SUPERVISOR NOTIFICATION
Request ID: {help_request.id}
Question: {help_request.question}
Caller: {help_request.caller_phone}
Time: {help_request.created_at.strftime('%Y-%m-%d %H:%M:%S')}
        """)
        
        # In production: 
        # await send_sms(supervisor_phone, message)
        # await send_slack_notification(channel, message)
    
    async def handle_supervisor_response(
        self,
        request_id: int,
        answer: str,
        supervisor_id: str
    ):
        """
        Handle supervisor's response to a help request.
        
        This is called by the API when supervisor submits an answer.
        """
        help_request = self.db.query(HelpRequest).filter(
            HelpRequest.id == request_id
        ).first()
        
        if not help_request:
            logger.error(f"Help request {request_id} not found")
            return
        
        # Update request
        help_request.status = RequestStatus.RESOLVED
        help_request.supervisor_answer = answer
        help_request.supervisor_id = supervisor_id
        help_request.resolved_at = datetime.utcnow()
        
        # Add to knowledge base
        knowledge_entry = self.knowledge_service.add_knowledge(
            question=help_request.question,
            answer=answer,
            source="supervisor",
            created_by=supervisor_id
        )
        
        help_request.knowledge_entry_id = knowledge_entry.id
        
        self.db.commit()
        
        # Send follow-up to caller
        await self._send_followup(help_request)
        
        logger.info(f"Resolved help request #{request_id} and updated knowledge base")
    
    async def _send_followup(self, help_request: HelpRequest):
        """
        Send follow-up message to original caller.
        
        In production, this would send an SMS or make a callback.
        """
        message = f"""Hi! This is Glamour Salon. You asked: "{help_request.question}"

Here's the answer: {help_request.supervisor_answer}

If you have any other questions, feel free to call us back at any time!"""
        
        logger.info(f"""
FOLLOW-UP MESSAGE
To: {help_request.caller_phone}
Message: {message[:100]}
        """)
        
        help_request.followup_sent = datetime.utcnow()
        self.db.commit()
        
        # In production:
        # await send_sms(help_request.caller_phone, message)


async def entrypoint(ctx: JobContext):
    """
    LiveKit job entry point.
    
    This is called when a new call/room is created.
    """
    logger.info(f"Starting agent for room: {ctx.room.name}")
    
    # Initialize database session
    db = SessionLocal()
    receptionist = SalonReceptionist(db)
    
    try:
        # Set up voice assistant with OpenAI
        initial_ctx = llm.ChatContext().append(
            role="system",
            text=receptionist.get_system_prompt()
        )
        
        assistant = voice_assistant.VoiceAssistant(
            vad=silero.VAD.load(),
            stt=openai.STT(),
            llm=openai.LLM(),
            tts=openai.TTS(),
            chat_ctx=initial_ctx,
        )
        
        # Start the assistant
        assistant.start(ctx.room)
        
        await asyncio.sleep(1)
        await assistant.say(
            "Hello! Thank you for calling Glamour Salon. How may I help you today?",
            allow_interruptions=True
        )
        
    except Exception as e:
        logger.error(f"Error in agent: {e}", exc_info=True)
    finally:
        db.close()


def run_agent():
    """Run the LiveKit agent."""
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            api_key=settings.livekit_api_key,
            api_secret=settings.livekit_api_secret,
            ws_url=settings.livekit_url,
        )
    )


if __name__ == "__main__":
    run_agent()

