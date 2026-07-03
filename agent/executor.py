"""
Executor engine — orchestrates the agent's task execution pipeline.

Iterates through the planner-generated task list, dispatches each task
to the correct tool, accumulates results, and handles errors with
retry logic.
"""

from __future__ import annotations

import logging
import traceback
from datetime import datetime

from agent.models import ExecutionLog, TaskItem, TaskStatus
from agent.tools import get_tool

logger = logging.getLogger(__name__)

MAX_RETRIES = 2


async def execute_plan(
    tasks: list[TaskItem],
    user_request: str,
    api_key: str,
) -> tuple[dict, list[ExecutionLog]]:
    """
    Execute all tasks in the plan sequentially.

    Parameters
    ----------
    tasks : list[TaskItem]
        Ordered task list from the planner.
    user_request : str
        The original user request (passed into context).
    api_key : str
        Gemini API key for LLM calls.

    Returns
    -------
    tuple[dict, list[ExecutionLog]]
        (shared context with all accumulated results, execution logs)
    """
    context: dict = {"user_request": user_request}
    logs: list[ExecutionLog] = []

    logs.append(ExecutionLog(
        step="init",
        message=f"Starting execution of {len(tasks)} tasks.",
        status="info",
    ))

    for task in tasks:
        task.status = TaskStatus.IN_PROGRESS
        logs.append(ExecutionLog(
            step=f"task_{task.id}",
            message=f"Starting: {task.description}",
            status="in_progress",
        ))

        success = False
        last_error = ""

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                tool_fn = get_tool(task.tool.value)
                result = await tool_fn(context, task.parameters, api_key)

                task.result = result
                task.status = TaskStatus.COMPLETED
                task.retries = attempt - 1

                logs.append(ExecutionLog(
                    step=f"task_{task.id}",
                    message=f"Completed: {task.description}",
                    status="completed",
                ))
                success = True
                break

            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                logger.warning(
                    "Task %d attempt %d failed: %s",
                    task.id, attempt, last_error,
                )
                logs.append(ExecutionLog(
                    step=f"task_{task.id}",
                    message=f"Attempt {attempt} failed: {last_error}",
                    status="retry" if attempt < MAX_RETRIES else "failed",
                ))
                task.retries = attempt

        if not success:
            task.status = TaskStatus.FAILED
            task.result = f"Failed after {MAX_RETRIES} attempts: {last_error}"
            logs.append(ExecutionLog(
                step=f"task_{task.id}",
                message=f"Task permanently failed: {task.description}",
                status="failed",
            ))
            logger.error(
                "Task %d permanently failed: %s\n%s",
                task.id, last_error, traceback.format_exc(),
            )
            # Continue with remaining tasks — don't halt the whole pipeline

    # Final summary
    completed = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)
    failed = sum(1 for t in tasks if t.status == TaskStatus.FAILED)

    logs.append(ExecutionLog(
        step="summary",
        message=f"Execution finished: {completed}/{len(tasks)} tasks completed, {failed} failed.",
        status="completed" if failed == 0 else "partial",
    ))

    return context, logs
