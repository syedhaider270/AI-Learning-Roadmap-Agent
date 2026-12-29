"""
app.py - Streamlit Frontend for AI Learning Roadmap Assistant.

A modern, ChatGPT-inspired web application powered by a single CrewAI agent
(LearningRoadmapAgent), Google Gemini API, Tavily Search API, and Python tools.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List

import streamlit as st
from dotenv import load_dotenv

from agent import DEFAULT_GEMINI_MODEL, run_learning_agent

load_dotenv()

# ---------------------------------------------------------------------------
# Page Configuration & Custom CSS
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AI Learning Roadmap Assistant",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Global spacing & clean typography */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1050px;
    }

    /* Branding header in sidebar */
    .brand-box {
        background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
        color: #FFFFFF;
        padding: 1rem 1.1rem;
        border-radius: 14px;
        margin-bottom: 1rem;
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.22);
    }
    .brand-title {
        font-size: 1.08rem;
        font-weight: 700;
        margin: 0;
        line-height: 1.3;
    }
    .brand-tagline {
        font-size: 0.8rem;
        opacity: 0.9;
        margin: 0.25rem 0 0 0;
    }

    /* Welcome hero card */
    .welcome-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 1.8rem 2rem;
        margin-bottom: 1.4rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    .welcome-card h2 {
        margin: 0 0 0.5rem 0;
        color: #1E293B;
        font-size: 1.65rem;
    }
    .welcome-card p {
        color: #475569;
        font-size: 0.98rem;
        line-height: 1.6;
        margin: 0;
    }

    /* Status badges */
    .status-pill {
        display: inline-block;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 0.35rem;
        margin-bottom: 0.35rem;
    }
    .status-ok {
        background-color: #DCFCE7;
        color: #166534;
    }
    .status-warn {
        background-color: #FEF3C7;
        color: #92400E;
    }

    /* Roadmap metric cards */
    .metric-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        text-align: center;
    }
    .metric-label {
        font-size: 0.74rem;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.2rem;
    }
    .metric-value {
        font-size: 1.05rem;
        font-weight: 700;
        color: #1E293B;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

SUGGESTED_PROMPTS = [
    ("🐍 Python Programming", "I want to become proficient in Python programming within 3 months. I can study 10 hours per week. Create a complete roadmap."),
    ("🏭 Production Planning", "I want to learn Production Planning and Control from scratch. I have basic mechanical engineering knowledge and can dedicate 8 hours per week. Create a complete roadmap covering beginner to advanced levels."),
    ("📊 Data Analytics (8 Wks)", "Create an 8-week learning roadmap for Data Analytics assuming 9 hours per week, starting as a beginner."),
    ("🤖 GenAI & Agentic AI", "I want to master Generative AI and Agentic AI. Build a complete roadmap from beginner to advanced with practical projects."),
    ("📈 Advanced Excel", "Develop a structured roadmap to go from basic to advanced Excel skills in 6 weeks with 6 hours per week."),
    ("📋 Project Management", "Create a comprehensive Project Management learning roadmap for a beginner studying 7 hours per week."),
]


# ---------------------------------------------------------------------------
# Helpers: Secrets, Session State, Roadmap Rendering
# ---------------------------------------------------------------------------

def _get_secret(key: str, default: str = "") -> str:
    """Safely read a secret from Streamlit secrets or environment variables."""
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def _init_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "active_roadmap" not in st.session_state:
        st.session_state.active_roadmap = None
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None
    if "chat_sessions" not in st.session_state:
        st.session_state.chat_sessions = []


def _strip_json_block(text: str) -> str:
    """Hide raw trailing JSON payload from the chat bubble while preserving markdown."""
    return re.sub(r"```json\s*\{.*?\}\s*```", "", text, flags=re.DOTALL | re.IGNORECASE).strip()


def render_roadmap_visuals(roadmap: Dict[str, Any]) -> None:
    """Render an interactive, visually polished view of the active roadmap."""
    overview = roadmap.get("overview", {})
    phases = roadmap.get("phases", [])
    schedule = roadmap.get("weekly_schedule", [])
    projects = roadmap.get("practical_projects", [])
    assessments = roadmap.get("assessments_and_milestones", [])

    st.markdown("---")
    st.subheader(f"🗺️ Interactive Roadmap: {overview.get('skill', 'Your Learning Plan')}")

    c1, c2, c3, c4 = st.columns(4)
    metrics = [
        (c1, "Start → Target", f"{overview.get('starting_proficiency', 'Beginner')} → {overview.get('target_proficiency', 'Advanced')}"),
        (c2, "Duration (Est.)", f"{overview.get('estimated_duration_weeks', 12)} Weeks"),
        (c3, "Weekly Pace", f"{overview.get('hours_per_week', 8):g} hrs / week"),
        (c4, "Total Effort (Est.)", f"{overview.get('total_estimated_hours', 96):g} hrs"),
    ]
    for col, label, val in metrics:
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{val}</div></div>',
                unsafe_allow_html=True,
            )

    if overview.get("note"):
        st.caption(f"ℹ️ {overview['note']}")

    tab_phases, tab_weekly, tab_projects, tab_prereqs = st.tabs([
        "📚 Learning Phases",
        "📅 Weekly Schedule",
        "🛠️ Projects & Milestones",
        "✅ Prerequisites & Outcome",
    ])

    with tab_phases:
        for phase in phases:
            with st.expander(
                f"Phase {phase.get('phase_number')}: {phase.get('title')}",
                expanded=(phase.get("phase_number") == 1),
            ):
                st.markdown(f"**Focus:** {phase.get('focus', '')}")
                st.markdown("**Key Topics:**")
                for t in phase.get("topics", []):
                    st.markdown(f"- {t}")
                if phase.get("exercises"):
                    st.markdown("**Practical Exercises:**")
                    for ex in phase["exercises"]:
                        st.markdown(f"- {ex}")
                if phase.get("project"):
                    st.info(f"**Phase Project:** {phase['project']}")
                if phase.get("assessment"):
                    st.success(f"**Assessment Milestone:** {phase['assessment']}")

    with tab_weekly:
        for item in schedule:
            with st.expander(
                f"Week {item.get('week')} — Phase {item.get('phase')} ({item.get('estimated_hours', 0):g} hrs): {item.get('phase_title', '')}",
                expanded=False,
            ):
                st.markdown(f"**Objective:** {item.get('learning_objective', '')}")
                st.markdown("**Topics:** " + ", ".join(item.get("topics", [])))
                st.markdown(f"**Exercise / Milestone:** {item.get('practical_exercise', '')}")
                st.markdown(f"**Expected Outcome:** {item.get('expected_outcome', '')}")
                bd = item.get("hour_breakdown", {})
                if bd:
                    st.caption(
                        f"Suggested split — Study: {bd.get('concept_study', 0):g}h | "
                        f"Practice: {bd.get('hands_on_practice', 0):g}h | "
                        f"Review: {bd.get('review_and_assessment', 0):g}h"
                    )

    with tab_projects:
        col_p, col_a = st.columns(2)
        with col_p:
            st.markdown("#### Practical Projects")
            for p in projects:
                st.markdown(f"- **Phase {p.get('phase')}:** {p.get('title')}")
        with col_a:
            st.markdown("#### Assessments & Milestones")
            for a in assessments:
                st.markdown(f"- **Phase {a.get('phase')}:** {a.get('milestone')}")

    with tab_prereqs:
        st.markdown("#### Prerequisites")
        for req in roadmap.get("prerequisites", []):
            st.markdown(f"- {req}")
        st.markdown("#### Final Learning Outcome")
        st.write(roadmap.get("final_learning_outcome", ""))


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

_init_session_state()

with st.sidebar:
    st.markdown(
        """
        <div class="brand-box">
            <div class="brand-title">🧭 AI Learning Roadmap Assistant</div>
            <div class="brand-tagline">Your Personal AI Learning Planner</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_new, col_clr = st.columns(2)
    with col_new:
        if st.button("➕ New Chat", use_container_width=True):
            if st.session_state.messages:
                first_user = next(
                    (m["content"][:32] + "…" for m in st.session_state.messages if m["role"] == "user"),
                    "Saved Session",
                )
                st.session_state.chat_sessions.append(first_user)
            st.session_state.messages = []
            st.session_state.active_roadmap = None
            st.session_state.pending_prompt = None
            st.rerun()
    with col_clr:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.active_roadmap = None
            st.rerun()

    if st.session_state.chat_sessions:
        with st.expander("🕘 Previous Sessions", expanded=False):
            for idx, title in enumerate(reversed(st.session_state.chat_sessions[-5:]), 1):
                st.caption(f"{idx}. {title}")

    st.markdown("---")
    st.markdown("### 🔑 API Configuration")

    gemini_key_input = st.text_input(
        "Google Gemini API Key",
        value=_get_secret("GOOGLE_API_KEY"),
        type="password",
        help="Required. Get a free key at Google AI Studio.",
    )
    tavily_key_input = st.text_input(
        "Tavily Search API Key (Optional)",
        value=_get_secret("TAVILY_API_KEY"),
        type="password",
        help="Optional. Enables live web research for courses, docs, and tutorials.",
    )
    model_options = [
        "gemini/gemini-2.5-flash",
        "gemini/gemini-2.5-pro",
        "gemini/gemini-2.0-flash",
    ]
    default_model = _get_secret("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    if default_model not in model_options:
        model_options.insert(0, default_model)
    gemini_model = st.selectbox("Gemini Model", options=model_options, index=0)

    # Clear Status Indicators
    gemini_ok = bool(gemini_key_input.strip())
    tavily_ok = bool(tavily_key_input.strip())
    g_badge = (
        '<span class="status-pill status-ok">● Gemini Ready</span>'
        if gemini_ok
        else '<span class="status-pill status-warn">● Gemini Missing</span>'
    )
    t_badge = (
        '<span class="status-pill status-ok">● Tavily Ready</span>'
        if tavily_ok
        else '<span class="status-pill status-warn">● Tavily Optional</span>'
    )
    st.markdown(f"{g_badge}{t_badge}", unsafe_allow_html=True)

    with st.expander("🧰 Available Agent Tools", expanded=False):
        st.markdown(
            f"- **LearningResourceSearchTool:** {'✅ Live' if tavily_ok else '⚠️ Offline (no key)'}\n"
            "- **LearningRoadmapGeneratorTool:** ✅ Ready\n"
            "- **RoadmapModificationTool:** ✅ Ready"
        )

    st.markdown("---")
    st.caption("Powered by **1 CrewAI Agent** (`LearningRoadmapAgent`) + **Google Gemini**.")


# ---------------------------------------------------------------------------
# Main Chat Area
# ---------------------------------------------------------------------------

if not st.session_state.messages:
    st.markdown(
        """
        <div class="welcome-card">
            <h2>Welcome to AI Learning Roadmap Assistant!</h2>
            <p>
                <strong>What would you like to learn today?</strong><br>
                Tell me your current skill level, learning objectives, and available study time.
                I'll help you build a structured learning journey.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### 💡 Try a suggested prompt:")
    cols = st.columns(3)
    for idx, (label, prompt_text) in enumerate(SUGGESTED_PROMPTS):
        with cols[idx % 3]:
            if st.button(label, use_container_width=True, key=f"sug_{idx}"):
                st.session_state.pending_prompt = prompt_text
                st.rerun()

# Render existing conversation
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "🧭"):
        display_text = _strip_json_block(msg["content"]) if msg["role"] == "assistant" else msg["content"]
        st.markdown(display_text)

# Handle chat input or clicked suggested prompt
user_input = st.chat_input("Ask about any skill, request a roadmap, or modify your plan...")
active_prompt = st.session_state.pending_prompt or user_input
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if active_prompt:
    st.session_state.messages.append({"role": "user", "content": active_prompt})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(active_prompt)

    with st.chat_message("assistant", avatar="🧭"):
        with st.spinner("LearningRoadmapAgent is reasoning and selecting tools..."):
            response_text, updated_roadmap, error_msg = run_learning_agent(
                user_message=active_prompt,
                conversation_history=st.session_state.messages[:-1],
                active_roadmap=st.session_state.active_roadmap,
                gemini_api_key=gemini_key_input,
                tavily_api_key=tavily_key_input,
                gemini_model=gemini_model,
            )

        if error_msg:
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})
        else:
            display_text = _strip_json_block(response_text)
            st.markdown(display_text)
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            if updated_roadmap:
                st.session_state.active_roadmap = updated_roadmap

# Render interactive visual roadmap below the chat whenever one is active
if st.session_state.active_roadmap:
    render_roadmap_visuals(st.session_state.active_roadmap)
