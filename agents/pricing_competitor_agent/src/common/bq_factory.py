
import os
import logging
from typing import Optional

from google.adk.apps import App
from google.adk.runners import Runner
from common.streaming_a2a import to_a2a_streaming

# Import default services for Runner
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.auth.credential_service.in_memory_credential_service import InMemoryCredentialService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.sessions.in_memory_session_service import InMemorySessionService

# Import BQ Plugin
from google.adk.plugins.bigquery_agent_analytics_plugin import BigQueryAgentAnalyticsPlugin

logger = logging.getLogger(__name__)

def create_a2a_app_with_bq(root_agent, app_name: str):
    """
    Creates a Starlette app for the given agent with BigQuery Analytics enabled.
    
    Args:
        root_agent: The ADK Agent instance.
        app_name: The name of the app (should match directory name for adk web consistency, 
                  though less critical for pure A2A remote agents).
                  
    Returns:
        Starlette app ready to be run with uvicorn.
    """
    
    # 1. Initialize BQ Plugin
    bq_plugin = None
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    dataset_id = os.getenv("BIGQUERY_DATASET")

    if project_id and dataset_id:
        logger.info(f"Enabling BigQuery Analytics for {app_name} (Project: {project_id}, Dataset: {dataset_id})")
        bq_plugin = BigQueryAgentAnalyticsPlugin(
            project_id=project_id,
            dataset_id=dataset_id,
        )
    else:
        logger.warning(f"BigQuery Analytics disabled for {app_name}: Missing GOOGLE_CLOUD_PROJECT or BIGQUERY_DATASET")

    # 2. Wrap in App
    app_instance = App(
        name=app_name,
        root_agent=root_agent,
        plugins=[bq_plugin] if bq_plugin else []
    )

    # 3. Define Runner Factory
    async def runner_factory():
        # Mirroring default services from to_a2a but using our App instance
        return Runner(
            app=app_instance,
            # Explicitly providing defaults to match standard behavior
            artifact_service=InMemoryArtifactService(),
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
            credential_service=InMemoryCredentialService(),
        )

    # 4. Convert to A2A using the factory with streaming enabled
    # to_a2a requires 'agent' arg even if we provide a runner that uses an app.
    # We pass root_agent as the 'agent' arg, and our custom runner via factory.
    return to_a2a_streaming(root_agent, runner=runner_factory)
