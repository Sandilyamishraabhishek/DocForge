"""
Pydantic models for the autonomous AI agent.

Defines the request/response schemas and internal data structures
used throughout the agent pipeline.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Status of an individual task in the execution plan."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ToolName(str, Enum):
    """Available tools the agent can invoke."""
    RESEARCH_TOPIC = "research_topic"
    GENERATE_CONTENT = "generate_content"
    REVIEW_CONTENT = "review_content"
    CREATE_DOCUMENT = "create_document"


class TaskItem(BaseModel):
    """A single task in the agent's execution plan."""
    id: int = Field(..., description="Sequential task ID")
    description: str = Field(..., description="What this task accomplishes")
    tool: ToolName = Field(..., description="Which tool to use for this task")
    parameters: dict = Field(
        default_factory=dict,
        description="Parameters to pass to the tool",
    )
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    result: Optional[str] = Field(
        default=None,
        description="Output produced by the tool after execution",
    )
    retries: int = Field(default=0, description="Number of retry attempts made")


class AgentRequest(BaseModel):
    """Incoming request payload for POST /agent."""
    request: str = Field(
        ...,
        min_length=10,
        max_length=5000,
        description="Natural language request describing the document to produce",
    )


class ExecutionLog(BaseModel):
    """A single log entry from the execution pipeline."""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    step: str
    message: str
    status: str = "info"


class AgentResponse(BaseModel):
    """Response payload returned by POST /agent."""
    request: str = Field(..., description="Original user request")
    assumptions: list[str] = Field(
        default_factory=list,
        description="Assumptions the agent made when planning",
    )
    tasks: list[TaskItem] = Field(
        default_factory=list,
        description="The agent-generated task list with execution results",
    )
    execution_log: list[ExecutionLog] = Field(
        default_factory=list,
        description="Chronological log of the agent's actions",
    )
    document_filename: str = Field(
        default="",
        description="Filename of the generated .docx document",
    )
    download_url: str = Field(
        default="",
        description="URL to download the generated document",
    )
    summary: str = Field(
        default="",
        description="Brief summary of what the agent produced",
    )
