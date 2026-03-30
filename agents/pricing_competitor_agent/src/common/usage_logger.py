
import logging
import os
from typing import Optional
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin

# --------------------------------------------------------------------------------
# Cloud Logging Setup
# --------------------------------------------------------------------------------
HAS_CLOUD_LOGGING = False
try:
    import google.cloud.logging
    from google.cloud.logging.handlers import CloudLoggingHandler
    HAS_CLOUD_LOGGING = True
except ImportError:
    pass

# Configure a specific logger for usage metrics
usage_logger = logging.getLogger("usage_logger")
usage_logger.setLevel(logging.INFO)

def _setup_logger():
    """Configures the usage logger with Cloud Logging if available."""
    # Avoid adding handlers multiple times
    if usage_logger.handlers:
        return

    project_id = os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("GCP_PROJECT_ID")
    
    if HAS_CLOUD_LOGGING and project_id:
        try:
            # client = google.cloud.logging.Client(project=project_id)
            # handler = CloudLoggingHandler(client, name="agent_usage_log")
            # usage_logger.addHandler(handler)
            
            stream_handler = logging.StreamHandler()
            usage_logger.addHandler(stream_handler)
            
            usage_logger.info(f"[UsageLogger] Native logging initialized for project: {project_id}")
        except Exception as e:
            usage_logger.warning(f"[UsageLogger] Failed to initialize Native Logging: {e}")
            usage_logger.addHandler(logging.StreamHandler())
    else:
        # Fallback to standard logging (stdout)
        if not usage_logger.handlers:
             usage_logger.addHandler(logging.StreamHandler())
        usage_logger.info("[UsageLogger] Cloud Logging not initialized (missing project ID or library). Logging to stdout only.")

# Initialize the logger configuration once on module load
_setup_logger()


# --------------------------------------------------------------------------------
class UsageLoggingPlugin(BasePlugin):
    """
    Plugin to log token usage metrics after an LLM call.
    Attach this to the 'plugins' list of the ADK App or Runner.
    """
    def __init__(self):
        super().__init__(name="usage_logger_plugin")

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> Optional[LlmResponse]:
        try:
            agent_name = "UnknownAgent"
            if hasattr(callback_context, "agent_name") and callback_context.agent_name:
                 agent_name = callback_context.agent_name
            
            if llm_response.usage_metadata:
                meta = llm_response.usage_metadata
                
                # Extract standard metrics
                prompt_tokens = meta.prompt_token_count or 0
                candidate_tokens = meta.candidates_token_count or 0
                total_tokens = meta.total_token_count or 0
                # Note: 'thoughts_token_count' might not exist in all GenAI SDK versions. Use getattr.
                thought_tokens = getattr(meta, 'thoughts_token_count', 0)
                
                log_payload = {
                    "agent_id": agent_name,
                    "prompt_tokens": prompt_tokens,
                    "candidate_tokens": candidate_tokens,
                    "thought_tokens": thought_tokens,
                    "total_tokens": total_tokens,
                    "event": "usage_report"
                }
                
                # Log structured data 
                usage_logger.info(
                    f"Usage Report | Agent: {agent_name} | Total: {total_tokens}",
                    extra={"json_fields": log_payload} 
                )
                
            else:
                usage_logger.warning(f"Usage Report | Agent: {agent_name} | No usage metadata available.")
                
        except Exception as e:
            # Prevent logging errors from crashing the agent flow
            logging.error(f"Failed to log usage metrics for {agent_name}: {e}")
        
        # Return None to allow the normal flow to continue
        return None
