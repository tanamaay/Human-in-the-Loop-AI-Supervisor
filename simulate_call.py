#!/usr/bin/env python3
"""
Simulate a phone call to test the system without LiveKit.

This script simulates the AI agent receiving questions and escalating when needed.
"""
import asyncio
import httpx
from datetime import datetime

API_BASE = "http://localhost:8000/api"


async def simulate_call(question: str, caller_phone: str = "+1-555-0123"):
    """Simulate a call with a specific question."""
    print(f"\n{'='*60}")
    print(f"SIMULATED CALL")
    print(f"{'='*60}")
    print(f"Caller: {caller_phone}")
    print(f"Question: {question}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    # First, try to find answer in knowledge base
    async with httpx.AsyncClient() as client:
        try:
            # Search knowledge base
            search_response = await client.get(f"{API_BASE}/knowledge/search/{question}")
            search_result = search_response.json()
            
            if search_result.get("found"):
                print("[OK] AI FOUND ANSWER IN KNOWLEDGE BASE:")
                print(f"   {search_result['entry']['answer']}\n")
                print("   [Call would end here - customer satisfied]\n")
                return
            
            # No answer found - escalate
            print("[?] AI DOESN'T KNOW THE ANSWER - ESCALATING...")
            print("   'That's a great question. Let me check with my supervisor")
            print("   and get back to you with the accurate information.'\n")
            
            # Create help request
            help_request_data = {
                "question": question,
                "context": "Simulated call - customer needs information",
                "caller_phone": caller_phone,
                "caller_name": "Test Customer",
                "call_sid": f"sim_call_{datetime.now().timestamp()}"
            }
            
            response = await client.post(
                f"{API_BASE}/help-requests",
                json=help_request_data
            )
            
            if response.status_code == 200:
                request = response.json()
                print(f"[!] HELP REQUEST CREATED:")
                print(f"   Request ID: #{request['id']}")
                print(f"   Status: {request['status']}")
                print(f"   Timeout: {request['timeout_at']}")
                print("\n   -> Supervisor has been notified")
                print("   -> Customer told: 'We'll call you back soon!'\n")
            else:
                print(f"[X] ERROR: {response.status_code}")
                print(f"   {response.text}\n")
        
        except Exception as e:
            print(f"[X] ERROR: {e}\n")


async def main():
    """Run simulation scenarios."""
    print("\n" + "="*60)
    print("AI RECEPTIONIST CALL SIMULATOR")
    print("="*60)
    print("\nThis simulates calls to test the escalation flow.")
    print("The API server must be running on http://localhost:8000\n")
    
    # Test scenarios
    scenarios = [
        {
            "question": "What are your hours?",
            "caller": "+1-555-0001",
            "description": "Question with known answer"
        },
        {
            "question": "Do you offer wedding hair packages?",
            "caller": "+1-555-0002",
            "description": "Question requiring escalation"
        },
        {
            "question": "Can I get a discount for large group bookings?",
            "caller": "+1-555-0003",
            "description": "Policy question requiring supervisor"
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n{'#'*60}")
        print(f"SCENARIO {i}: {scenario['description']}")
        print(f"{'#'*60}")
        
        await simulate_call(scenario['question'], scenario['caller'])
        
        if i < len(scenarios):
            print("[...] Waiting 2 seconds before next scenario...\n")
            await asyncio.sleep(2)
    
    print("\n" + "="*60)
    print("[DONE] SIMULATION COMPLETE")
    print("="*60)
    print("\nNext steps:")
    print("1. Open http://localhost:8000/ui in your browser")
    print("2. View the pending help requests")
    print("3. Submit answers as a supervisor")
    print("4. Watch the knowledge base grow!\n")


if __name__ == "__main__":
    asyncio.run(main())

