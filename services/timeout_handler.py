"""Background service to handle timeout of pending help requests."""
import asyncio
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from db import SessionLocal
from db.models import HelpRequest, RequestStatus

logger = logging.getLogger("timeout-handler")
logger.setLevel(logging.INFO)


class TimeoutHandler:
    """
    Handles timeout of pending help requests.
    
    Design decisions:
    - Runs as background service
    - Checks for expired requests periodically
    - Marks requests as unresolved if timeout exceeded
    - Notifies caller about timeout (in production)
    """
    
    def __init__(self, check_interval: int = 60):
        """
        Initialize timeout handler.
        
        Args:
            check_interval: How often to check for timeouts (in seconds)
        """
        self.check_interval = check_interval
        self.running = False
    
    async def start(self):
        """Start the timeout handler service."""
        self.running = True
        logger.info("Timeout handler started")
        
        while self.running:
            try:
                await self.check_timeouts()
            except Exception as e:
                logger.error(f"Error checking timeouts: {e}", exc_info=True)
            
            await asyncio.sleep(self.check_interval)
    
    async def check_timeouts(self):
        """Check for and handle timed out requests."""
        db = SessionLocal()
        try:
            now = datetime.utcnow()
            
            # Find pending requests that have timed out
            timed_out_requests = db.query(HelpRequest).filter(
                HelpRequest.status == RequestStatus.PENDING,
                HelpRequest.timeout_at <= now
            ).all()
            
            if not timed_out_requests:
                return
            
            logger.warning(f"Found {len(timed_out_requests)} timed out requests")
            
            for request in timed_out_requests:
                await self.handle_timeout(request, db)
        
        finally:
            db.close()
    
    async def handle_timeout(self, request: HelpRequest, db: Session):
        """
        Handle a timed out request.
        
        In production, this would:
        1. Notify the supervisor that the request timed out
        2. Notify the customer with an apology
        3. Escalate to higher-level support
        4. Create alerts/metrics
        """
        logger.warning(f"""

Request ID: {request.id:44} 
Question: {request.question[:47]:47} 
Caller: {request.caller_phone:50} 
Timeout: {request.timeout_at.strftime('%Y-%m-%d %H:%M:%S'):51} 

        """)
        
        # Mark as unresolved
        request.status = RequestStatus.UNRESOLVED
        request.resolved_at = datetime.utcnow()
        
        # In production: Send notification to customer
        timeout_message = f"""Hi! This is Glamour Salon. 

We apologize, but we're still working on getting an answer to your question: "{request.question}"

A supervisor will call you back as soon as possible. Thank you for your patience!"""
        
        logger.info(f"Would send timeout notification to {request.caller_phone}")
        # await send_sms(request.caller_phone, timeout_message)
        
        # In production: Alert supervisors
        # await send_supervisor_alert(request)
        
        db.commit()
    
    def stop(self):
        """Stop the timeout handler service."""
        self.running = False
        logger.info("Timeout handler stopped")


async def run_timeout_handler():
    """Run the timeout handler as a standalone service."""
    handler = TimeoutHandler(check_interval=60)
    
    try:
        await handler.start()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
        handler.stop()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(run_timeout_handler())

