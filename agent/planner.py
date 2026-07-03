"""
Planner module — LLM-based multi-step task planner.

The planner receives a natural language request and uses Google Gemini
to decompose it into a structured, ordered task list. This is the core
of the agent's autonomous planning capability.
"""

from __future__ import annotations

import json
import logging
import re

from google import genai
from google.genai import types

from agent.models import TaskItem, ToolName

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompt that instructs the LLM to act as a planning agent
# ---------------------------------------------------------------------------
PLANNER_SYSTEM_PROMPT = """\
You are an autonomous planning agent. Your job is to decompose a user request
into a concrete, ordered list of tasks that will ultimately produce a polished
Microsoft Word document.

Available tools you can assign to each task:
- research_topic  : Gather information, facts, data, or context about a subject.
- generate_content: Write structured prose — sections, bullet points, paragraphs.
- review_content  : Review and refine previously generated content for quality.
- create_document : Assemble all generated content into the final Word document.

Rules:
1. Output ONLY valid JSON — no markdown fences, no commentary.
2. Return a JSON object with two keys:
   - "assumptions": a list of strings — any assumptions you made about the
     request (especially for ambiguous or under-specified requests).
   - "tasks": a list of task objects, each with:
       "id"          : sequential integer starting at 1
       "description" : what this task accomplishes
       "tool"        : one of the tool names above
       "parameters"  : an object with a "topic" or "section" key describing
                       what to research/write/review
3. The LAST task must always be create_document.
4. Include at least one research_topic task and one review_content task.
5. For complex or ambiguous requests, note your assumptions clearly.
6. Create 4–8 tasks — enough to be thorough but not excessive.
"""


async def create_plan(
    user_request: str,
    api_key: str,
    model_name: str = "gemini-2.0-flash",
) -> tuple[list[TaskItem], list[str]]:
    """
    Use the LLM to generate an execution plan from a natural language request.

    Returns
    -------
    tuple[list[TaskItem], list[str]]
        (ordered task list, list of assumptions the agent made)
    """
    is_mock = not api_key or api_key == "your_gemini_api_key_here" or api_key.lower() == "mock"
    if is_mock:
        logger.info("Running planner in MOCK mode...")
        req_lower = user_request.lower()
        if "restaurant" in req_lower or "ordering" in req_lower:
            assumptions = [
                "Assumed a mid-sized local restaurant looking to add digital sales channels.",
                "Assumed standard integration patterns for delivery tracking without third-party logistics API costs.",
                "Target platform is hybrid iOS/Android mobile app to maximize user reach."
            ]
            raw_tasks = [
                {
                    "id": 1,
                    "description": "Research mobile app requirements and design patterns for local restaurants.",
                    "tool": "research_topic",
                    "parameters": {"topic": "restaurant mobile app with online ordering and tracking"}
                },
                {
                    "id": 2,
                    "description": "Generate executive summary and project vision.",
                    "tool": "generate_content",
                    "parameters": {"section": "Executive Summary & Vision"}
                },
                {
                    "id": 3,
                    "description": "Generate detailed functional specifications (ordering flow, delivery tracking).",
                    "tool": "generate_content",
                    "parameters": {"section": "Functional Specifications"}
                },
                {
                    "id": 4,
                    "description": "Review and refine proposal draft for flow and professional tone.",
                    "tool": "review_content",
                    "parameters": {}
                },
                {
                    "id": 5,
                    "description": "Assemble final proposal Word document.",
                    "tool": "create_document",
                    "parameters": {}
                }
            ]
        elif "meeting" in req_lower or "gdpr" in req_lower or "q3" in req_lower:
            assumptions = [
                "Assumed marketing's September launch is a critical driver but engineering performance testing requires mitigation.",
                "Assumed GDPR concerns will restrict user data processing to EU regions only.",
                "Assumed a hybrid launch strategy that addresses legal compliance first, followed by phased engineering rollouts."
            ]
            raw_tasks = [
                {
                    "id": 1,
                    "description": "Research GDPR compliance in EU markets and performance testing standards.",
                    "tool": "research_topic",
                    "parameters": {"topic": "GDPR compliance and performance testing latency requirements"}
                },
                {
                    "id": 2,
                    "description": "Generate meeting summary and detail stakeholder positions.",
                    "tool": "generate_content",
                    "parameters": {"section": "Meeting Summary & Stakeholder Positions"}
                },
                {
                    "id": 3,
                    "description": "Generate strategic recommendations and phased roadmap.",
                    "tool": "generate_content",
                    "parameters": {"section": "Strategic Recommendations & Phased Launch Plan"}
                },
                {
                    "id": 4,
                    "description": "Review and refine meeting minutes and recommendations.",
                    "tool": "review_content",
                    "parameters": {}
                },
                {
                    "id": 5,
                    "description": "Assemble final meeting minutes and recommendations Word document.",
                    "tool": "create_document",
                    "parameters": {}
                }
            ]
        else:
            assumptions = [
                "Assumed standard business proposal framework based on user request."
            ]
            raw_tasks = [
                {
                    "id": 1,
                    "description": f"Research key themes related to: {user_request[:50]}...",
                    "tool": "research_topic",
                    "parameters": {"topic": user_request}
                },
                {
                    "id": 2,
                    "description": "Generate draft content.",
                    "tool": "generate_content",
                    "parameters": {"section": "Main Proposal Content"}
                },
                {
                    "id": 3,
                    "description": "Review and refine draft for clarity.",
                    "tool": "review_content",
                    "parameters": {}
                },
                {
                    "id": 4,
                    "description": "Assemble final Word document.",
                    "tool": "create_document",
                    "parameters": {}
                }
            ]

        tasks: list[TaskItem] = []
        for rt in raw_tasks:
            tasks.append(
                TaskItem(
                    id=rt["id"],
                    description=rt["description"],
                    tool=ToolName(rt["tool"]),
                    parameters=rt.get("parameters", {}),
                )
            )
        logger.info("Mock plan created with %d tasks.", len(tasks))
        return tasks, assumptions

    client = genai.Client(api_key=api_key)

    prompt = f"User request:\n{user_request}\n\nCreate the task plan as JSON."

    logger.info("Sending request to planner LLM (%s)…", model_name)
    response = await client.aio.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=PLANNER_SYSTEM_PROMPT,
        ),
    )

    raw_text = response.text.strip()
    logger.debug("Raw planner response:\n%s", raw_text)

    # --- Parse the JSON response -----------------------------------------
    plan_data = _parse_llm_json(raw_text)

    assumptions: list[str] = plan_data.get("assumptions", [])
    raw_tasks: list[dict] = plan_data.get("tasks", [])

    if not raw_tasks:
        raise ValueError("Planner returned an empty task list.")

    tasks: list[TaskItem] = []
    for raw_task in raw_tasks:
        # Normalise the tool name so minor LLM variations still work
        tool_str = raw_task.get("tool", "").strip().lower()
        try:
            tool = ToolName(tool_str)
        except ValueError:
            # Best-effort mapping
            tool = _fuzzy_match_tool(tool_str)

        tasks.append(
            TaskItem(
                id=raw_task["id"],
                description=raw_task["description"],
                tool=tool,
                parameters=raw_task.get("parameters", {}),
            )
        )

    # Guarantee the plan ends with create_document
    if tasks[-1].tool != ToolName.CREATE_DOCUMENT:
        tasks.append(
            TaskItem(
                id=len(tasks) + 1,
                description="Assemble all content into the final Word document.",
                tool=ToolName.CREATE_DOCUMENT,
                parameters={},
            )
        )

    logger.info("Plan created with %d tasks.", len(tasks))
    return tasks, assumptions


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_llm_json(text: str) -> dict:
    """
    Robustly parse JSON from LLM output, stripping markdown fences
    and other common artefacts.
    """
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find a JSON object in the text
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group())
        raise ValueError(f"Could not parse planner JSON:\n{text}")


def _fuzzy_match_tool(tool_str: str) -> ToolName:
    """Map common LLM variations to the correct ToolName."""
    mapping = {
        "research": ToolName.RESEARCH_TOPIC,
        "generate": ToolName.GENERATE_CONTENT,
        "write": ToolName.GENERATE_CONTENT,
        "review": ToolName.REVIEW_CONTENT,
        "refine": ToolName.REVIEW_CONTENT,
        "create": ToolName.CREATE_DOCUMENT,
        "document": ToolName.CREATE_DOCUMENT,
        "assemble": ToolName.CREATE_DOCUMENT,
    }
    for key, tool in mapping.items():
        if key in tool_str:
            return tool
    # Default to generate_content as safest fallback
    logger.warning("Unknown tool '%s', defaulting to generate_content.", tool_str)
    return ToolName.GENERATE_CONTENT
