#!/usr/bin/env python3
"""Run the timeout handler service."""
import asyncio
import logging
from services.timeout_handler import run_timeout_handler

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("Starting timeout handler service...")
    asyncio.run(run_timeout_handler())

