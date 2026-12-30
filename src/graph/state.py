from typing import Any, Literal, TypedDict


class AgentState(TypedDict, total=False):
    # Input
    input_type: Literal["post", "slides"]
    raw_content: str
    post_tone: str

    # Execution trace (UI mein live steps dikhane ke liye)
    trace: list[str]

    # Branch A & B (LinkedIn Posts)
    gatekeeper_result: dict[str, Any]
    job_match: dict[str, Any]
    email_draft: dict[str, Any]
    scholarship_audit: dict[str, Any]

    # Branch C (Slides to LinkedIn Post)
    slide_analysis: dict[str, Any]
    post_draft: str
    critic_review: dict[str, Any]
    retry_count: int

    # Final MCP Action Output
    final_action_result: dict[str, Any]
