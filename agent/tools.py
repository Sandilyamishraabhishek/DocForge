"""
Tools module — callable tools the agent can invoke during execution.

Each tool is an async function with a standard signature:
    async def execute(context: dict, params: dict, api_key: str) -> str

The context dict accumulates results across the pipeline so that
later tools can reference earlier outputs.
"""

from __future__ import annotations

import logging
from typing import Callable, Awaitable

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

# Type alias for a tool function
ToolFunc = Callable[[dict, dict, str], Awaitable[str]]


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------
_TOOL_REGISTRY: dict[str, ToolFunc] = {}


def register_tool(name: str):
    """Decorator that registers a tool function by name."""
    def wrapper(fn: ToolFunc) -> ToolFunc:
        _TOOL_REGISTRY[name] = fn
        return fn
    return wrapper


def get_tool(name: str) -> ToolFunc:
    """Retrieve a registered tool by name."""
    if name not in _TOOL_REGISTRY:
        raise KeyError(f"Unknown tool: {name}")
    return _TOOL_REGISTRY[name]


# ---------------------------------------------------------------------------
# Shared LLM helper
# ---------------------------------------------------------------------------
async def _call_llm(
    prompt: str,
    api_key: str,
    system_instruction: str = "",
    model_name: str = "gemini-2.0-flash",
) -> str:
    """Send a prompt to the Gemini model and return the text response."""
    is_mock = not api_key or api_key == "your_gemini_api_key_here" or api_key.lower() == "mock"
    if is_mock:
        logger.info("Calling _call_llm in MOCK mode...")
        prompt_lower = prompt.lower()
        
        # 1. Research Topic responses
        if "research the following topic" in prompt_lower or "research_topic" in prompt_lower:
            if "restaurant" in prompt_lower or "ordering" in prompt_lower:
                return (
                    "## Executive Summary of Restaurant App Research\n"
                    "Based on industry benchmarks, mobile apps for local restaurants with online ordering and tracking see a 20-30% increase in average ticket size.\n\n"
                    "### Key Feature Requirements\n"
                    "- **Seamless Ordering Interface**: Simplified menu navigation, item customization options (e.g., extra cheese, gluten-free), and saved order history.\n"
                    "- **Real-time Delivery Tracking**: GPS location tracking of the courier, estimated time of arrival (ETA) updates, and SMS notifications.\n"
                    "- **Customer Engagement**: Push notifications for promotional offers, loyalty programs, and automated review requests.\n\n"
                    "### Technical Stack Recommendations\n"
                    "- **Frontend**: Flutter or React Native for cross-platform app delivery.\n"
                    "- **Backend**: Node.js/Python API server with PostgreSQL database.\n"
                    "- **Payment Gateway**: Stripe or Braintree integration for secure digital transactions."
                )
            elif "gdpr" in prompt_lower or "compliance" in prompt_lower:
                return (
                    "## GDPR and EU Market Research Summary\n"
                    "Expanding software products to the European Union (EU) requires strict adherence to the General Data Protection Regulation (GDPR).\n\n"
                    "### Essential Compliance Pillars\n"
                    "- **Data Sovereignty**: EU user data must be processed and stored on servers located within the EU. Personal data transfers outside the European Economic Area (EEA) are heavily restricted.\n"
                    "- **User Rights Management**: Implementation of features allowing users to request data access, rectification, porting, and deletion ('right to be forgotten').\n"
                    "- **Consent Management**: Clear, granular opt-in mechanisms for tracking, cookies, and marketing emails.\n\n"
                    "### Performance Testing Guidelines\n"
                    "- **Latency Benchmarks**: EU endpoints must maintain sub-100ms response times for core API actions.\n"
                    "- **Load Simulation**: Simulate peak user concurrency to identify DB bottlenecks and caching opportunities using tools like k6 or locust."
                )
            else:
                return (
                    "## General Topic Research Notes\n"
                    "This document contains preliminary research notes compiled in response to the user's request.\n\n"
                    "### Key Findings\n"
                    "- **Current Industry Trends**: Growth of AI-assisted document workflows, automated report generation, and structured outputs.\n"
                    "- **Standard Best Practices**: Formatting documents with a clear heading structure (H1, H2, H3), bulleted lists, and standard styling for legibility.\n"
                    "- **Quality Assurance**: Multiple review stages are essential to guarantee readability and factual correctness."
                )
                
        # 2. Content Generation responses
        if "now write the following section" in prompt_lower:
            # Executive Summary (Restaurant)
            if "executive summary" in prompt_lower:
                return (
                    "## Executive Summary & Vision\n"
                    "In today's highly competitive food service landscape, establishing a direct digital connection with patrons is critical. This proposal outlines the strategy, architecture, and timeline for developing a custom, brand-focused mobile application for our local restaurant, featuring integrated online ordering and real-time delivery tracking.\n\n"
                    "By bypassing third-party aggregator services (such as UberEats or Grubhub), the restaurant will reclaim complete control over customer data, eliminate high commissions, and establish a high-margin direct sales channel. The platform will serve as the technical cornerstone for the restaurant's future digital marketing and customer loyalty initiatives."
                )
            # Functional Specifications (Restaurant)
            elif "functional specifications" in prompt_lower or "ordering flow" in prompt_lower:
                return (
                    "## Functional Specifications\n"
                    "The proposed application will consist of three core components: the Customer App, the Driver App, and the Admin Dashboard. Below are the functional specifications for the initial launch (v1.0):\n\n"
                    "### Customer Ordering & Customization\n"
                    "- **Interactive Menu**: Dynamic digital menu categories with photos, prices, and allergen details.\n"
                    "- **Order Builder**: Custom options builder enabling customers to add, modify, or remove ingredients.\n"
                    "- **Cart & Secure Checkout**: Frictionless checkout supporting credit card payments via Stripe integration.\n\n"
                    "### Delivery Tracking\n"
                    "- **Courier Assignment**: Auto-dispatch of orders to active delivery drivers.\n"
                    "- **Map Visualization**: Real-time map displaying the driver's current coordinates during delivery.\n"
                    "- **Status Notifications**: Push notifications sent at key stages: 'Order Confirmed', 'Out for Delivery', and 'Delivered'."
                )
            # Meeting Summary (Q3 Product Planning)
            elif "meeting summary" in prompt_lower or "stakeholder" in prompt_lower:
                return (
                    "## Meeting Summary & Stakeholder Positions\n"
                    "During the Q3 product planning meeting, the leadership team reviewed plans for the upcoming EU market expansion. The discussion highlighted several conflicting priorities across different business units:\n\n"
                    "### Stakeholder Demands & Concerns\n"
                    "- **Legal (GDPR Risks)**: Expressed strong reservations regarding data storage architectures. Legal insisted that launching without full GDPR compliance (specifically user consent and local server residency) poses severe financial and regulatory risks.\n"
                    "- **Engineering (Performance Testing)**: Requested a launch delay to conduct comprehensive performance and scale testing to ensure regional latency meets our strict quality standards.\n"
                    "- **Marketing (Time-to-Market)**: Insists on keeping the scheduled September launch date to align with planned promotional campaigns and capitalize on peak seasonal demand."
                )
            # Recommendations (Q3 Product Planning)
            elif "recommendations" in prompt_lower or "phased launch" in prompt_lower:
                return (
                    "## Strategic Recommendations & Phased Launch Plan\n"
                    "To balance the conflicting goals of marketing, engineering, and legal, we propose a phased launch strategy that satisfies regulatory, quality, and market window demands:\n\n"
                    "### Phased Roadmap\n"
                    "- **Phase 1: Compliance Readiness (July - August)**: Implement local database sharding to restrict EU user data to European datacenters, satisfying legal GDPR requirements.\n"
                    "- **Phase 2: Closed Beta Launch (September)**: Proceed with a soft-launch in the EU market to a restricted user base (marketing target). This meets the September launch deadline for marketing while limiting legal risk and system load.\n"
                    "- **Phase 3: Scale Testing & Full Rollout (October)**: Engineering conducts live performance testing using telemetry from the closed beta. A general public release will follow once latency benchmarks are met."
                )
            else:
                return (
                    "## Main Proposal Content\n"
                    "This section details the primary implementation strategy for the project. By focusing on modular code architecture and standard engineering methodologies, the team will ensure that the final software deliverable is both scalable and maintainable.\n\n"
                    "### Technical Execution Pillars\n"
                    "- **Code Modularity**: Clear separation of concerns between raw API endpoints, business logic orchestration, and output format conversion.\n"
                    "- **Continuous Integration**: Automated linting and unit testing to intercept regression issues early.\n"
                    "- **Scalable Infrastructure**: Horizontal scaling capability to handle spike traffic periods."
                )
                
        # 3. Review / Refine responses
        if "review all sections" in prompt_lower or "refined version" in prompt_lower:
            is_restaurant = "restaurant" in prompt_lower or "ordering" in prompt_lower
            
            if is_restaurant:
                return (
                    "# Project Proposal: Mobile Ordering & Delivery Tracking Application\n\n"
                    "## Executive Summary & Vision\n"
                    "In today's highly competitive food service landscape, establishing a direct digital connection with patrons is critical. This proposal outlines the strategy, architecture, and timeline for developing a custom, brand-focused mobile application for our local restaurant, featuring integrated online ordering and real-time delivery tracking.\n\n"
                    "By bypassing third-party aggregator services (such as UberEats or Grubhub), the restaurant will reclaim complete control over customer data, eliminate high commissions, and establish a high-margin direct sales channel. The platform will serve as the technical cornerstone for the restaurant's future digital marketing and customer loyalty initiatives.\n\n"
                    "## Functional Specifications\n"
                    "The proposed application will consist of three core components: the Customer App, the Driver App, and the Admin Dashboard. Below are the functional specifications for the initial launch (v1.0):\n\n"
                    "### Customer Ordering & Customization\n"
                    "- **Interactive Menu**: Dynamic digital menu categories with photos, prices, and allergen details.\n"
                    "- **Order Builder**: Custom options builder enabling customers to add, modify, or remove ingredients.\n"
                    "- **Cart & Secure Checkout**: Frictionless checkout supporting credit card payments via Stripe integration.\n\n"
                    "### Delivery Tracking\n"
                    "- **Courier Assignment**: Auto-dispatch of orders to active delivery drivers.\n"
                    "- **Map Visualization**: Real-time map displaying the driver's current coordinates during delivery.\n"
                    "- **Status Notifications**: Push notifications sent at key stages: 'Order Confirmed', 'Out for Delivery', and 'Delivered'."
                )
            else:
                return (
                    "# Executive Memo: Q3 Product Planning & EU Expansion Recommendations\n\n"
                    "## Meeting Summary & Stakeholder Positions\n"
                    "During the Q3 product planning meeting, the leadership team reviewed plans for the upcoming EU market expansion. The discussion highlighted several conflicting priorities across different business units:\n\n"
                    "### Stakeholder Demands & Concerns\n"
                    "- **Legal (GDPR Risks)**: Expressed strong reservations regarding data storage architectures. Legal insisted that launching without full GDPR compliance (specifically user consent and local server residency) poses severe financial and regulatory risks.\n"
                    "- **Engineering (Performance Testing)**: Requested a launch delay to conduct comprehensive performance and scale testing to ensure regional latency meets our strict quality standards.\n"
                    "- **Marketing (Time-to-Market)**: Insists on keeping the scheduled September launch date to align with planned promotional campaigns and capitalize on peak seasonal demand.\n\n"
                    "## Strategic Recommendations & Phased Launch Plan\n"
                    "To balance the conflicting goals of marketing, engineering, and legal, we propose a phased launch strategy that satisfies regulatory, quality, and market window demands:\n\n"
                    "### Phased Roadmap\n"
                    "- **Phase 1: Compliance Readiness (July - August)**: Implement local database sharding to restrict EU user data to European datacenters, satisfying legal GDPR requirements.\n"
                    "- **Phase 2: Closed Beta Launch (September)**: Proceed with a soft-launch in the EU market to a restricted user base (marketing target). This meets the September launch deadline for marketing while limiting legal risk and system load.\n"
                    "- **Phase 3: Scale Testing & Full Rollout (October)**: Engineering conducts live performance testing using telemetry from the closed beta. A general public release will follow once latency benchmarks are met."
                )

        return "## Default Section\nThis is a mock LLM section content generated by the agent's offline system."

    client = genai.Client(api_key=api_key)
    response = await client.aio.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction or None,
        ),
    )
    return response.text.strip()


# ---------------------------------------------------------------------------
# Tool: research_topic
# ---------------------------------------------------------------------------
@register_tool("research_topic")
async def research_topic(context: dict, params: dict, api_key: str) -> str:
    """
    Research a topic using the LLM's knowledge base.

    Gathers relevant facts, data points, and background information
    that downstream content-generation tasks can use.
    """
    topic = params.get("topic", params.get("section", "general topic"))
    user_request = context.get("user_request", "")

    system = (
        "You are a research assistant. Provide thorough, factual, and "
        "well-organized research notes on the given topic. Include relevant "
        "statistics, best practices, and key considerations. Format your "
        "output with clear headings and bullet points."
    )
    prompt = (
        f"Original user request: {user_request}\n\n"
        f"Research the following topic in depth:\n{topic}\n\n"
        "Provide comprehensive research notes that will be used to write "
        "a professional business document."
    )

    logger.info("Researching topic: %s", topic)
    result = await _call_llm(prompt, api_key, system_instruction=system)

    # Store in context for downstream tasks
    research_key = f"research_{len(context.get('research', []))}"
    context.setdefault("research", []).append(
        {"topic": topic, "content": result, "key": research_key}
    )

    return result


# ---------------------------------------------------------------------------
# Tool: generate_content
# ---------------------------------------------------------------------------
@register_tool("generate_content")
async def generate_content(context: dict, params: dict, api_key: str) -> str:
    """
    Generate structured document content (sections, paragraphs, lists).

    Uses accumulated research and previous content to produce coherent,
    professional prose suitable for a Word document.
    """
    section = params.get("section", params.get("topic", "main content"))
    user_request = context.get("user_request", "")

    # Gather all prior research for context
    research_notes = "\n\n".join(
        f"--- Research: {r['topic']} ---\n{r['content']}"
        for r in context.get("research", [])
    )

    # Gather previously generated sections
    prev_sections = "\n\n".join(
        f"--- Section: {s['section']} ---\n{s['content']}"
        for s in context.get("sections", [])
    )

    system = (
        "You are a professional business writer. Write polished, structured "
        "content suitable for a formal document. Use clear headings, "
        "well-organized paragraphs, and bullet points where appropriate. "
        "The tone should be professional yet accessible."
    )
    prompt = (
        f"Original user request: {user_request}\n\n"
        f"Research notes available:\n{research_notes}\n\n"
        f"Previously written sections:\n{prev_sections}\n\n"
        f"Now write the following section:\n{section}\n\n"
        "Write professional, structured content. Use markdown-style headings "
        "(## for main headings, ### for sub-headings) and bullet points."
    )

    logger.info("Generating content for section: %s", section)
    result = await _call_llm(prompt, api_key, system_instruction=system)

    context.setdefault("sections", []).append(
        {"section": section, "content": result}
    )

    return result


# ---------------------------------------------------------------------------
# Tool: review_content
# ---------------------------------------------------------------------------
@register_tool("review_content")
async def review_content(context: dict, params: dict, api_key: str) -> str:
    """
    Review and refine all generated content for quality, coherence,
    and consistency before document assembly.
    """
    user_request = context.get("user_request", "")

    all_sections = "\n\n".join(
        f"--- Section: {s['section']} ---\n{s['content']}"
        for s in context.get("sections", [])
    )

    system = (
        "You are a senior editor reviewing a business document. Your job is "
        "to refine the content for clarity, consistency, professional tone, "
        "and logical flow. Fix any issues and return the improved content. "
        "Preserve the structure (headings, bullet points) but improve the "
        "writing quality."
    )
    prompt = (
        f"Original user request: {user_request}\n\n"
        f"Content to review and refine:\n{all_sections}\n\n"
        "Review all sections for quality, consistency, and completeness. "
        "Return the refined version of ALL sections combined. "
        "Use markdown-style headings (## for main headings, ### for sub-headings)."
    )

    logger.info("Reviewing and refining all generated content…")
    result = await _call_llm(prompt, api_key, system_instruction=system)

    # Replace sections with the refined version
    context["refined_content"] = result

    return result


# ---------------------------------------------------------------------------
# Tool: create_document
# ---------------------------------------------------------------------------
@register_tool("create_document")
async def create_document(context: dict, params: dict, api_key: str) -> str:
    """
    Assemble the final Word document from all accumulated content.

    This tool delegates to the document.generator module to build
    a professionally formatted .docx file.
    """
    # Import here to avoid circular imports
    from document.generator import generate_docx

    user_request = context.get("user_request", "")

    # Use refined content if available, otherwise concatenate raw sections
    content = context.get("refined_content")
    if not content:
        content = "\n\n".join(
            s["content"] for s in context.get("sections", [])
        )

    if not content:
        content = "No content was generated. Please try again with a more specific request."

    logger.info("Assembling final Word document…")
    filepath = generate_docx(
        content=content,
        user_request=user_request,
    )

    context["document_path"] = filepath
    return f"Document generated successfully: {filepath}"
