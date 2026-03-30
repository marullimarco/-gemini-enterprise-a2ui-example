
"""
Custom to_a2a implementation to enable streaming.
"""
from __future__ import annotations
import logging
from typing import Optional, Union, Callable
import json
from pathlib import Path

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.agent_execution.context import RequestContext
from a2a.types import AgentCard
from starlette.applications import Starlette

from google.adk.agents.base_agent import BaseAgent
from google.adk.runners import Runner
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor, A2aAgentExecutorConfig
from google.adk.a2a.converters.request_converter import convert_a2a_request_to_agent_run_request, AgentRunRequest
from google.adk.a2a.converters.part_converter import convert_a2a_part_to_genai_part, A2APartToGenAIPartConverter
from google.adk.a2a.utils.agent_card_builder import AgentCardBuilder

# Default service imports for Runner factory
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.auth.credential_service.in_memory_credential_service import InMemoryCredentialService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions.in_memory_session_service import InMemorySessionService

logger = logging.getLogger(__name__)

def convert_a2a_request_to_agent_run_request_streaming(
    request: RequestContext,
    part_converter: A2APartToGenAIPartConverter = convert_a2a_part_to_genai_part,
) -> AgentRunRequest:
    """Converts request and enables streaming."""
    # Use the original converter
    agent_run_request = convert_a2a_request_to_agent_run_request(request, part_converter)
    
    # Ensure run_config exists
    if agent_run_request.run_config is None:
        agent_run_request.run_config = RunConfig()
        
    # Enable streaming
    logger.info(f"Setting streaming mode to SSE for request in {agent_run_request.run_config}")
    agent_run_request.run_config.streaming_mode = StreamingMode.SSE
    
    # Fix session persistence: Use session_id from metadata if available
    if request.metadata and "session_id" in request.metadata:
        logger.info(f"Overriding session_id with metadata value: {request.metadata['session_id']}")
        agent_run_request.session_id = request.metadata["session_id"]
        
        # Also update user_id if present to keep it consistent
        if "user_id" in request.metadata:
             agent_run_request.user_id = request.metadata["user_id"]

    return agent_run_request

def _load_agent_card(
    agent_card: Optional[Union[AgentCard, str]],
) -> Optional[AgentCard]:
  """Load agent card from various sources."""
  if agent_card is None:
    return None

  if isinstance(agent_card, str):
    try:
      path = Path(agent_card)
      with path.open("r", encoding="utf-8") as f:
        agent_card_data = json.load(f)
        return AgentCard(**agent_card_data)
    except Exception as e:
      raise ValueError(
          f"Failed to load agent card from {agent_card}: {e}"
      ) from e
  else:
    return agent_card

def to_a2a_streaming(
    agent: BaseAgent,
    *,
    host: str = "localhost",
    port: int = 8000,
    protocol: str = "http",
    agent_card: Optional[Union[AgentCard, str]] = None,
    runner: Optional[Runner] = None,
) -> Starlette:
    """Same as to_a2a but enables streaming."""
    # Set up ADK logging to ensure logs are visible when using uvicorn directly
    adk_logger = logging.getLogger("google_adk")
    adk_logger.setLevel(logging.INFO)

    async def create_runner() -> Runner:
        """Create a runner for the agent."""
        return Runner(
            app_name=agent.name or "adk_agent",
            agent=agent,
            # Use minimal services - in a real implementation these could be configured
            artifact_service=InMemoryArtifactService(),
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
            credential_service=InMemoryCredentialService(),
        )

    # Create A2A components
    task_store = InMemoryTaskStore()
    
    # Use custom config for executor to enable streaming
    executor_config = A2aAgentExecutorConfig(
        request_converter=convert_a2a_request_to_agent_run_request_streaming
    )

    agent_executor = A2aAgentExecutor(
        runner=runner or create_runner,
        config=executor_config
    )

    request_handler = DefaultRequestHandler(
        agent_executor=agent_executor, task_store=task_store
    )

    # Use provided agent card or build one from the agent
    rpc_url = f"{protocol}://{host}:{port}/"
    provided_agent_card = _load_agent_card(agent_card)

    card_builder = AgentCardBuilder(
        agent=agent,
        rpc_url=rpc_url,
    )

    # Create a Starlette app that will be configured during startup
    app = Starlette()

    # Add startup handler to build the agent card and configure A2A routes
    async def setup_a2a():
        print("DEBUG: setup_a2a started")
        logger.info("DEBUG: setup_a2a started")
        try:
            # Use provided agent card or build one asynchronously
            if provided_agent_card is not None:
                final_agent_card = provided_agent_card
                print("DEBUG: Using provided agent card")
            else:
                print("DEBUG: Building agent card...")
                final_agent_card = await card_builder.build()
                print("DEBUG: Agent card built")

            # Create the A2A Starlette application
            a2a_app_obj = A2AStarletteApplication(
                agent_card=final_agent_card,
                http_handler=request_handler,
            )

            # Add A2A routes to the main app
            print(f"DEBUG: Adding routes to app. Current routes: {len(app.routes)}")
            a2a_app_obj.add_routes_to_app(
                app,
            )
            print(f"DEBUG: Routes added. New routes count: {len(app.routes)}")
            for r in app.routes:
                print(f"DEBUG: Route: {r}")

        except Exception as e:
            print(f"DEBUG: setup_a2a FAILED: {e}")
            logger.exception("setup_a2a FAILED")
            raise e

    # Store the setup function to be called during startup
    app.add_event_handler("startup", setup_a2a)

    return app
