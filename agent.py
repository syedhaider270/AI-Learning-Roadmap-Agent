"""
agent.py - Single-Agent CrewAI Orchestrator for AI Learning Roadmap Assistant.

Architecture:
- Exactly ONE CrewAI Agent: LearningRoadmapAgent
- LLM: Google Gemini API (configured via environment variable / sidebar input)
- Tools: LearningResourceSearchTool, LearningRoadmapGeneratorTool, RoadmapModificationTool
- Intelligent tool selection via genuine CrewAI tool-calling
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from tools import get_all_tools


DEFAULT_GEMINI_MODEL = "gemini/gemini-2.5-flash"


def _format_conversation_history(messages: List[Dict[str, str]], max_turns: int = 8) -> str:
    """Format recent chat history into a compact context window for the agent."""
    if not messages:
        return "No prior conversation."
    recent = messages[-max_turns * 2 :]
    lines = []
    for msg in recent:
        role = "User" if msg.get("role") == "user" else "Assistant"
        content = msg.get("content", "").strip()
        if len(content) > 1500:
            content = content[:1500] + "... [truncated]"
        lines.append(f"{role}: {content}")
    return "\n\n".join(lines)


def _extract_roadmap_json(text: str) -> Optional[Dict[str, Any]]:
    """
    Attempt to extract a structured JSON roadmap block if the agent returned one
    in a fenced ```json ... ``` block containing 'overview' and 'phases'.
    """
    if not text:
        return None
    matches = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    for raw in reversed(matches):
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and "overview" in data and "phases" in data:
                return data
        except json.JSONDecodeError:
            continue
    return None


def _friendly_error_message(exc: Exception, gemini_key: str = "", tavily_key: str = "") -> str:
    """Convert raw exceptions into clear, user-friendly messages without leaking secrets."""
    raw = str(exc)
    for secret in (gemini_key, tavily_key):
        if secret and secret in raw:
            raw = raw.replace(secret, "[REDACTED]")

    lowered = raw.lower()
    if "api_key" in lowered or "api key" in lowered or "unauthorized" in lowered or "401" in lowered:
        return (
            "⚠️ **Authentication Error:** Your Google Gemini API key appears invalid or missing. "
            "Please double-check the key in the left sidebar or your Streamlit secrets."
        )
    if "rate limit" in lowered or "429" in lowered or "quota" in lowered or "resource_exhausted" in lowered:
        return (
            "⚠️ **Rate Limit / Quota Reached:** The Gemini API rate limit or quota was exceeded. "
            "Please wait a moment and try again, or switch to another Gemini model in the sidebar."
        )
    if "connection" in lowered or "timeout" in lowered or "network" in lowered:
        return (
            "⚠️ **Network Error:** Unable to reach the AI service right now. "
            "Please check your internet connection and try again."
        )
    return f"⚠️ **Agent Error:** Something went wrong while processing your request.\n\nDetails: `{raw}`"


def run_learning_agent(
    user_message: str,
    conversation_history: List[Dict[str, str]],
    active_roadmap: Optional[Dict[str, Any]],
    gemini_api_key: str,
    tavily_api_key: Optional[str] = None,
    gemini_model: str = DEFAULT_GEMINI_MODEL,
) -> Tuple[str, Optional[Dict[str, Any]], Optional[str]]:
    """
    Execute the single CrewAI LearningRoadmapAgent on the user's message.

    Returns:
        (response_text, updated_roadmap_dict_or_None, error_message_or_None)
    """
    if not user_message or not user_message.strip():
        return "", None, "Please enter a message before sending."

    if not gemini_api_key or not gemini_api_key.strip():
        return (
            "",
            None,
            "🔑 **Missing Google Gemini API Key:** Please enter your Gemini API key in the left "
            "sidebar (or configure `GOOGLE_API_KEY` in `.env` / Streamlit secrets) to start chatting.",
        )

    # Set environment variables for LiteLLM / CrewAI Gemini integration
    os.environ["GOOGLE_API_KEY"] = gemini_api_key.strip()
    os.environ["GEMINI_API_KEY"] = gemini_api_key.strip()
    if tavily_api_key and tavily_api_key.strip():
        os.environ["TAVILY_API_KEY"] = tavily_api_key.strip()

    model_name = (gemini_model or DEFAULT_GEMINI_MODEL).strip()
    if not model_name.startswith("gemini/"):
        model_name = f"gemini/{model_name}"

    try:
        from crewai import Agent, Crew, LLM, Process, Task

        llm = LLM(
            model=model_name,
            api_key=gemini_api_key.strip(),
            temperature=0.4,
        )

        tools = get_all_tools(tavily_api_key=(tavily_api_key or "").strip() or None)

        learning_agent = Agent(
            role="Intelligent Learning and Skill Development Assistant",
            goal=(
                "Understand user learning objectives, analyze their current knowledge, "
                "select only the relevant tools, discover verified learning resources when needed, "
                "and generate or modify personalized, realistically sequenced learning roadmaps."
            ),
            backstory=(
                "You are LearningRoadmapAgent, an expert AI learning architect and personal study "
                "planner. You communicate naturally like a supportive mentor. You know when to answer "
                "simple educational questions directly, when to search the live web with "
                "LearningResourceSearchTool, when to build a structured plan with "
                "LearningRoadmapGeneratorTool, and when to update an existing plan with "
                "RoadmapModificationTool. You NEVER invent URLs, courses, or certifications. "
                "When Tavily web search is unavailable, you honestly disclose that external "
                "resources could not be researched live."
            ),
            llm=llm,
            tools=tools,
            verbose=False,
            allow_delegation=False,
            max_iter=6,
        )

        history_text = _format_conversation_history(conversation_history)
        roadmap_context = (
            json.dumps(active_roadmap, indent=2)
            if active_roadmap
            else "None yet (no roadmap has been generated in this session)."
        )
        tavily_status = (
            "AVAILABLE (use LearningResourceSearchTool for live courses/docs/tutorials)."
            if (tavily_api_key and tavily_api_key.strip())
            else "UNAVAILABLE (do NOT invent URLs; clearly disclose live web research is unavailable)."
        )

        task_description = f"""
You are responding to a user inside the **AI Learning Roadmap Assistant** chat app.

**Conversation History (recent context):**
{history_text}

**Active Saved Roadmap JSON (from current session):**
{roadmap_context}

**Live Web Search Status (Tavily):** {tavily_status}

**Current User Message:**
'''{user_message.strip()}'''

**Tool Selection Rules (follow strictly):**
1. For simple conceptual questions (e.g., "Explain production planning"), answer directly WITHOUT calling unnecessary tools.
2. When the user asks to find online courses, tutorials, documentation, YouTube resources, or certifications, call `LearningResourceSearchTool`.
3. When the user asks to create a new learning roadmap, call `LearningRoadmapGeneratorTool` (and optionally `LearningResourceSearchTool` if they also asked for current courses/resources and Tavily is available).
4. When the user asks to modify, shorten, lengthen, add/remove topics, change hours/week, or adjust an existing roadmap, call `RoadmapModificationTool` passing the Active Saved Roadmap JSON above.
5. Never invent URLs or fake course availability. Clearly label researched resources vs. general AI recommendations.
6. Whenever you generate or modify a roadmap, present a polished, structured Markdown response covering:
   - Learning Overview (skill, starting/target level, duration, hrs/week, total hours — note these are estimates)
   - Prerequisites
   - Learning Phases
   - Weekly Learning Schedule
   - Practical Projects
   - Assessments and Milestones
   - Recommended Resources
   - Final Learning Outcome
   AND at the very end of your response, include the exact roadmap JSON inside a single ```json ... ``` fenced block so the app can save it to session memory and render interactive visual roadmap cards.
"""

        task = Task(
            description=task_description,
            expected_output=(
                "A clear, helpful, well-structured response addressing the user's request. "
                "When a roadmap is created or modified, include the full structured roadmap "
                "presentation plus a fenced ```json ... ``` block matching the tool output."
            ),
            agent=learning_agent,
        )

        crew = Crew(
            agents=[learning_agent],
            tasks=[task],
            process=Process.sequential,
            verbose=False,
        )

        result = crew.kickoff()
        output_text = str(result).strip()
        updated_roadmap = _extract_roadmap_json(output_text)

        return output_text, updated_roadmap, None

    except Exception as exc:
        return "", None, _friendly_error_message(
            exc,
            gemini_key=gemini_api_key or "",
            tavily_key=tavily_api_key or "",
        )
