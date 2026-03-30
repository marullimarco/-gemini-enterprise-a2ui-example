import os
import sys
import asyncio
import logging

# Ensure project root is in sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))

from google.adk.runners import Runner
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

# Import the agent
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from agent import root_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    from dotenv import load_dotenv
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load_dotenv(os.path.join(project_dir, '.env'))
    load_dotenv(os.path.abspath(os.path.join(project_dir, "../../../.env"))) # Workspace root .env

    logger.info("Starting local agent evaluation...")

    
    # Initialize Runner
    runner = Runner(
        app_name="PricingAgentTest",
        agent=root_agent,
        artifact_service=InMemoryArtifactService(),
        session_service=InMemorySessionService(),
        memory_service=InMemoryMemoryService(),
    )
    
    session_id = "test_session_001"
    query = "Compare pricing for 'Nutella Hazelnut Spread' and tell me if we are competitive."
    
    logger.info(f"Sending query: {query}")
    
    content = types.Content(role='user', parts=[types.Part(text=query)])
    
    # Create session if not exists
    session = await runner.session_service.get_session(
        app_name=runner.app_name,
        user_id='user',
        session_id=session_id,
    )
    if not session:
        session = await runner.session_service.create_session(
            app_name=runner.app_name,
            user_id='user',
            state={},
            session_id=session_id,
        )

    # Run agent loop
    async for event in runner.run_async(

        session_id=session_id,
        user_id='user',
        new_message=content
    ):
        if hasattr(event, 'is_final_response') and event.is_final_response():
            logger.info("\n=== Final Agent Response ===\n")
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        print(part.text)
            break
        elif hasattr(event, 'is_log_entry') and event.is_log_entry():
             # Pretty print runner logs
             print(f"[Log] {event.text}")

if __name__ == "__main__":
    asyncio.run(main())
