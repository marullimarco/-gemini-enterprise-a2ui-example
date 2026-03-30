import contextvars
from typing import Optional
from a2a.server.tasks.task_updater import TaskUpdater

# Global context var to hold the current TaskUpdater
current_task_updater: contextvars.ContextVar[Optional[TaskUpdater]] = contextvars.ContextVar("current_task_updater", default=None)
