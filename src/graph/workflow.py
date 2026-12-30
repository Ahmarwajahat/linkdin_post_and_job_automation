from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.graph.state import AgentState
from src.agents.gatekeeper import classify_post
from src.agents.job_matcher import evaluate_job_match
from src.agents.email_drafter import draft_cold_email
from src.agents.scholarship_auditor import audit_scholarship
from src.agents.slide_analyzer import analyze_slides
from src.agents.post_writer import write_linkedin_post
from src.agents.post_critic import critique_post
from src.mcp_servers.gmail_mcp import send_email
from src.mcp_servers.linkedin_mcp import publish_linkedin_post


# --- NODES ---

def entry_router(state: AgentState) -> dict:
    trace = state.get("trace", [])
    return {"trace": trace + [f"Start ({state['input_type']})"]}


def gatekeeper_node(state: AgentState) -> dict:
    res = classify_post(state["raw_content"])
    return {
        "gatekeeper_result": res,
        "trace": state.get("trace", []) + [f"Gatekeeper -> {res['category']}"],
    }


def job_matcher_node(state: AgentState) -> dict:
    category = state["gatekeeper_result"]["category"]
    match = evaluate_job_match(state["raw_content"], category=category)
    return {
        "job_match": match,
        "trace": state.get("trace", []) + [f"Job Matcher -> Score: {match['match_score']}%"],
    }


def email_drafter_node(state: AgentState) -> dict:
    draft = draft_cold_email(state["raw_content"], state["job_match"])
    return {
        "email_draft": draft,
        "trace": state.get("trace", []) + ["Email Drafter -> Draft Ready (Waiting HITL Approval)"],
    }


def send_email_node(state: AgentState) -> dict:
    draft = state["email_draft"]
    res = send_email(
        to_email=draft["to_email"],
        subject=draft["subject"],
        body=draft["body"],
    )
    return {
        "final_action_result": res,
        "trace": state.get("trace", []) + [f"Gmail MCP -> {res['status']}"],
    }


def scholarship_auditor_node(state: AgentState) -> dict:
    audit = audit_scholarship(state["raw_content"])
    return {
        "scholarship_audit": audit,
        "trace": state.get("trace", []) + [f"Scholarship Auditor -> {audit['eligibility_status']}"],
    }


def slide_analyzer_node(state: AgentState) -> dict:
    analysis = analyze_slides(state["raw_content"])
    return {
        "slide_analysis": analysis,
        "retry_count": 0,
        "trace": state.get("trace", []) + [f"Slide Analyzer -> {analysis['topic_title']}"],
    }


def post_writer_node(state: AgentState) -> dict:
    feedback = state.get("critic_review", {}).get("feedback")
    tone = state.get("post_tone", "Technical Deep-Dive")
    draft = write_linkedin_post(state["slide_analysis"], tone=tone, critic_feedback=feedback)
    retries = state.get("retry_count", 0) + 1
    return {
        "post_draft": draft["post_text"],
        "retry_count": retries,
        "trace": state.get("trace", []) + [f"Post Writer (Attempt {retries})"],
    }


def post_critic_node(state: AgentState) -> dict:
    review = critique_post(state["post_draft"], state["slide_analysis"])
    return {
        "critic_review": review,
        "trace": state.get("trace", []) + [f"Post Critic -> Score: {review['score']}/10"],
    }


def publish_post_node(state: AgentState) -> dict:
    res = publish_linkedin_post(state["post_draft"])
    return {
        "final_action_result": res,
        "trace": state.get("trace", []) + [f"LinkedIn MCP -> {res['status']}"],
    }


# --- CONDITIONAL EDGES ---

def route_entry(state: AgentState) -> str:
    return "slide_analyzer_node" if state["input_type"] == "slides" else "gatekeeper_node"


def route_gatekeeper(state: AgentState) -> str:
    cat = state["gatekeeper_result"]["category"]
    if cat in ("TECH_JOB", "TEACHING_JOB"):
        return "job_matcher_node"
    if cat == "SCHOLARSHIP":
        return "scholarship_auditor_node"
    return END


def route_job_match(state: AgentState) -> str:
    return "email_drafter_node" if state["job_match"]["match_score"] >= 75 else END


def route_critic(state: AgentState) -> str:
    approved = state["critic_review"]["approved"]
    retries = state.get("retry_count", 1)
    if approved or retries >= 3:
        return "publish_post_node"
    return "post_writer_node"


# --- BUILD GRAPH ---

def build_workflow():
    graph = StateGraph(AgentState)

    graph.add_node("entry_router", entry_router)
    graph.add_node("gatekeeper_node", gatekeeper_node)
    graph.add_node("job_matcher_node", job_matcher_node)
    graph.add_node("email_drafter_node", email_drafter_node)
    graph.add_node("send_email_node", send_email_node)
    graph.add_node("scholarship_auditor_node", scholarship_auditor_node)
    graph.add_node("slide_analyzer_node", slide_analyzer_node)
    graph.add_node("post_writer_node", post_writer_node)
    graph.add_node("post_critic_node", post_critic_node)
    graph.add_node("publish_post_node", publish_post_node)

    graph.set_entry_point("entry_router")
    graph.add_conditional_edges("entry_router", route_entry)
    graph.add_conditional_edges("gatekeeper_node", route_gatekeeper)
    graph.add_conditional_edges("job_matcher_node", route_job_match)
    graph.add_edge("email_drafter_node", "send_email_node")
    graph.add_edge("send_email_node", END)
    graph.add_edge("scholarship_auditor_node", END)

    graph.add_edge("slide_analyzer_node", "post_writer_node")
    graph.add_edge("post_writer_node", "post_critic_node")
    graph.add_conditional_edges("post_critic_node", route_critic)
    graph.add_edge("publish_post_node", END)

    memory = MemorySaver()
    return graph.compile(
        checkpointer=memory,
        interrupt_before=["send_email_node", "publish_post_node"],
    )
