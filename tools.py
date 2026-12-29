"""
tools.py - Genuine CrewAI Tools for AI Learning Roadmap Assistant.

Contains three CrewAI BaseTool implementations with Pydantic input schemas:
1. LearningResourceSearchTool (Tavily Search API)
2. LearningRoadmapGeneratorTool (Python structured roadmap engine)
3. RoadmapModificationTool (Python roadmap updater & rescheduler)
"""

from __future__ import annotations

import json
import math
import os
from typing import Any, Dict, List, Optional, Type

from pydantic import BaseModel, Field

try:
    from crewai.tools import BaseTool
except ImportError:  # Fallback only for syntax checks in environments without crewai
    class BaseTool(BaseModel):  # type: ignore
        name: str = ""
        description: str = ""
        args_schema: Optional[Type[BaseModel]] = None

        def _run(self, *args: Any, **kwargs: Any) -> str:
            raise NotImplementedError


# ---------------------------------------------------------------------------
# Internal Knowledge Helpers (for realistic Python roadmap generation)
# ---------------------------------------------------------------------------

def _normalize_level(level: str) -> str:
    lvl = (level or "beginner").strip().lower()
    if any(k in lvl for k in ("scratch", "none", "new", "novice", "complete beginner", "zero")):
        return "Complete Beginner"
    if any(k in lvl for k in ("basic", "beginner", "elementary", "intro", "foundational")):
        return "Beginner"
    if any(k in lvl for k in ("inter", "working", "mid", "moderate")):
        return "Intermediate"
    if any(k in lvl for k in ("adv", "expert", "senior", "proficient", "master")):
        return "Advanced"
    return level.strip().title() if level else "Beginner"


def _build_default_phases(skill: str, start_level: str, target_level: str) -> List[Dict[str, Any]]:
    """Generate logically sequenced learning phases tailored to the skill."""
    skill_lower = skill.lower()

    if "production planning" in skill_lower or "ppc" in skill_lower:
        return [
            {
                "phase_number": 1,
                "title": "Fundamentals of Production Planning & Control (PPC)",
                "focus": "Core terminology, manufacturing systems, and process types",
                "topics": [
                    "Role and objectives of PPC in manufacturing",
                    "Production systems: Job shop, Batch, Mass, and Continuous flow",
                    "Bill of Materials (BOM) and product structure trees",
                    "Key KPIs: OEE, Lead Time, Cycle Time, Takt Time, and Throughput",
                ],
                "exercises": [
                    "Classify 5 real-world factories by production system type.",
                    "Construct a multi-level BOM for a simple mechanical assembly (e.g., bicycle or gearbox).",
                ],
                "project": "Create a PPC KPI & Process Mapping Workbook for a sample manufacturing plant.",
                "assessment": "Quiz on production systems, BOM explosion, and basic KPI calculations.",
            },
            {
                "phase_number": 2,
                "title": "Demand Forecasting & Aggregate Planning",
                "focus": "Predicting customer demand and balancing workforce/capacity",
                "topics": [
                    "Qualitative vs. Quantitative forecasting methods",
                    "Moving averages, Exponential smoothing, and Forecast error (MAD, MAPE, RMSE)",
                    "Sales & Operations Planning (S&OP) fundamentals",
                    "Chase, Level, and Hybrid aggregate planning strategies",
                ],
                "exercises": [
                    "Build a 12-month demand forecast in Excel using Moving Average and Exponential Smoothing.",
                    "Compare total cost of Level vs. Chase strategy for a seasonal product.",
                ],
                "project": "Develop an Excel-based Aggregate Production Plan with error-tracking metrics.",
                "assessment": "Hands-on case study evaluating forecast accuracy and selecting an S&OP strategy.",
            },
            {
                "phase_number": 3,
                "title": "Master Production Scheduling (MPS) & MRP",
                "focus": "Translating demand into time-phased production and material plans",
                "topics": [
                    "Master Production Schedule (MPS) time fences and Available-to-Promise (ATP)",
                    "Material Requirements Planning (MRP) logic: Gross/Net requirements, Lot sizing",
                    "Lot-sizing rules: L4L, EOQ, POQ, and Silver-Meal heuristic",
                    "Rough-Cut Capacity Planning (RCCP) and Capacity Requirements Planning (CRP)",
                ],
                "exercises": [
                    "Compute ATP for a 6-week MPS table with customer orders.",
                    "Execute a manual 3-level MRP explosion and compare L4L vs. EOQ costs.",
                ],
                "project": "Automated MRP & Inventory Replenishment Simulator in Excel or Python.",
                "assessment": "Timed MRP explosion and lot-sizing calculation exercise.",
            },
            {
                "phase_number": 4,
                "title": "Inventory Management & Shop Floor Scheduling",
                "focus": "Controlling stock levels and sequencing operations on the shop floor",
                "topics": [
                    "ABC, XYZ, and VED inventory classification",
                    "Safety stock, Reorder Point (ROP), and Service level trade-offs",
                    "Dispatching rules: FIFO, SPT, EDD, Critical Ratio (CR)",
                    "Theory of Constraints (TOC), Drum-Buffer-Rope, and Kanban/JIT pull systems",
                ],
                "exercises": [
                    "Perform an ABC analysis on a 50-SKU dataset.",
                    "Sequence 8 jobs using SPT and EDD and compare average flow time and tardiness.",
                ],
                "project": "Shop Floor Dispatching & Bottleneck Analysis Model using sample work orders.",
                "assessment": "Practical scenario resolving late orders via dispatching rules and TOC.",
            },
            {
                "phase_number": 5,
                "title": "Advanced PPC, Lean, ERP Systems & Capstone",
                "focus": "Modern digital tools, ERP workflows, and end-to-end integration",
                "topics": [
                    "MRP II and modern ERP workflows (SAP PP / Odoo MRP concepts)",
                    "Lean manufacturing integration: VSM, SMED, Heijunka leveling",
                    "Production dashboards and continuous improvement (PDCA)",
                    "Industry 4.0: Digital twins and AI-assisted demand/schedule optimization",
                ],
                "exercises": [
                    "Map a Current-State and Future-State Value Stream Map (VSM) for a bottleneck line.",
                    "Design an executive PPC dashboard tracking schedule adherence and inventory turns.",
                ],
                "project": "End-to-End PPC Capstone: Complete forecast, S&OP, MPS, MRP, and shop-floor schedule for a mid-sized manufacturer.",
                "assessment": "Capstone presentation and self-audit rubric covering all PPC stages.",
            },
        ]

    if "python" in skill_lower:
        return [
            {
                "phase_number": 1,
                "title": "Python Foundations & Environment Setup",
                "focus": "Core syntax, data types, and control flow",
                "topics": [
                    "Installing Python 3.11, VS Code, virtual environments (venv), and pip",
                    "Variables, primitive data types, strings, and input/output",
                    "Conditional statements (if/elif/else) and logical operators",
                    "Loops (for, while), break/continue, and basic debugging",
                ],
                "exercises": [
                    "Build a CLI unit converter and interactive tip calculator.",
                    "Solve 15 loop and string-manipulation coding drills.",
                ],
                "project": "Command-Line Personal Expense Tracker (in-memory).",
                "assessment": "Checkpoint quiz on control flow, data types, and debugging trace tables.",
            },
            {
                "phase_number": 2,
                "title": "Data Structures, Functions & Modular Code",
                "focus": "Writing reusable, clean, well-structured Python programs",
                "topics": [
                    "Lists, tuples, dictionaries, sets, and comprehensions",
                    "Functions, *args/**kwargs, scope, and lambda expressions",
                    "File I/O (TXT, CSV, JSON) and context managers",
                    "Error handling (try/except/finally) and custom exceptions",
                ],
                "exercises": [
                    "Refactor the Expense Tracker to persist data in JSON/CSV.",
                    "Write a log-file parser that summarizes error counts by category.",
                ],
                "project": "Automated CSV/JSON Data Cleaner & Summary Report Generator.",
                "assessment": "Code review checklist evaluating modularity, error handling, and PEP 8 style.",
            },
            {
                "phase_number": 3,
                "title": "Object-Oriented Programming & Core Ecosystem",
                "focus": "OOP design, testing, and working with external APIs",
                "topics": [
                    "Classes, objects, inheritance, composition, and dataclasses",
                    "Type hints, Pydantic basics, and writing unit tests with pytest",
                    "Consuming REST APIs with requests/httpx",
                    "Git & GitHub fundamentals for version control",
                ],
                "exercises": [
                    "Model a Library Management System using OOP classes and dataclasses.",
                    "Write pytest unit tests covering edge cases for your API wrapper.",
                ],
                "project": "Live Weather or Stock CLI Dashboard powered by a public REST API with automated tests.",
                "assessment": "Practical test: build and unit-test a small OOP module.",
            },
            {
                "phase_number": 4,
                "title": "Practical Data Analysis & Automation",
                "focus": "Applying Python to real-world data, automation, and scripts",
                "topics": [
                    "NumPy arrays and pandas DataFrames for data manipulation",
                    "Grouping, merging, pivoting, and data visualization with matplotlib",
                    "Task automation (file organization, scheduling, email/report templates)",
                    "Virtual environments, dependency pinning, and packaging basics",
                ],
                "exercises": [
                    "Analyze a messy sales CSV with pandas and produce 3 key charts.",
                    "Write a script that automatically organizes files in a folder by extension and date.",
                ],
                "project": "Automated Business Reporting Pipeline (clean data -> KPI summary -> exported charts/CSV).",
                "assessment": "End-to-end mini-project rubric evaluating correctness and reproducibility.",
            },
            {
                "phase_number": 5,
                "title": "Advanced Concepts & Portfolio Capstone",
                "focus": "Production readiness, performance, and portfolio deployment",
                "topics": [
                    "Decorators, generators, iterators, and context managers",
                    "Async programming basics (asyncio) and performance profiling",
                    "Building a lightweight web app/API (Streamlit or FastAPI)",
                    "README documentation, deployment, and portfolio polish",
                ],
                "exercises": [
                    "Convert a slow file-processing script to use generators and benchmark memory.",
                    "Expose one of your earlier utilities via a clean Streamlit interface.",
                ],
                "project": "Portfolio Capstone: Deployable Python Web App (e.g., Data Explorer or Task Automation Hub) hosted on GitHub.",
                "assessment": "Final portfolio review: code quality, tests, documentation, and live demo.",
            },
        ]

    # Generic high-quality adaptive 5-phase template for any skill
    return [
        {
            "phase_number": 1,
            "title": f"{skill} Foundations & Prerequisites",
            "focus": "Core terminology, setup, and mental models",
            "topics": [
                f"Overview of {skill}, industry landscape, and core terminology",
                f"Essential prerequisites and foundational concepts for {skill}",
                "Tooling, workspace setup, and core workflow introduction",
                "Fundamental principles and common beginner pitfalls",
            ],
            "exercises": [
                f"Set up your {skill} practice environment and complete a guided walkthrough.",
                f"Create a one-page cheat sheet summarizing key {skill} concepts.",
            ],
            "project": f"Starter Mini-Project: Apply basic {skill} concepts to a simple real-world example.",
            "assessment": f"Diagnostic quiz covering foundational {skill} vocabulary and core principles.",
        },
        {
            "phase_number": 2,
            "title": f"Core {skill} Concepts & Techniques",
            "focus": "Building hands-on fluency with essential methods",
            "topics": [
                f"Primary methods, frameworks, and standard practices in {skill}",
                "Structured problem-solving workflows",
                "Data/input handling, validation, and quality checks",
                "Interpreting outputs and troubleshooting common errors",
            ],
            "exercises": [
                f"Complete 3 guided practical drills targeting core {skill} techniques.",
                f"Analyze and improve an existing flawed {skill} example.",
            ],
            "project": f"Core Skills Project: Build a complete, working {skill} solution from scratch.",
            "assessment": f"Practical assignment evaluated against core {skill} best-practice criteria.",
        },
        {
            "phase_number": 3,
            "title": f"Intermediate {skill} Applications",
            "focus": "Combining techniques for realistic, multi-step workflows",
            "topics": [
                f"Integrating multiple {skill} concepts in end-to-end tasks",
                "Optimization, efficiency, and scalability practices",
                "Working with real-world constraints and messy scenarios",
                "Collaboration, documentation, and reporting standards",
            ],
            "exercises": [
                f"Solve a multi-part intermediate case study in {skill}.",
                "Peer/self-review your workflow to identify 3 optimization opportunities.",
            ],
            "project": f"Intermediate Case Study: End-to-end {skill} deliverable for a realistic business scenario.",
            "assessment": "Scenario-based knowledge check and workflow walkthrough.",
        },
        {
            "phase_number": 4,
            "title": f"Advanced {skill} Mastery & Specialization",
            "focus": "Deepening expertise, edge cases, and strategic thinking",
            "topics": [
                f"Advanced patterns, edge cases, and specialized domains in {skill}",
                "Performance tuning, automation, and modern best practices",
                "Evaluating trade-offs and architectural/strategic decisions",
                "Emerging trends and industry-recognized certifications",
            ],
            "exercises": [
                f"Implement an advanced feature or optimization in your Phase 3 project.",
                f"Write a short technical brief comparing two advanced {skill} approaches.",
            ],
            "project": f"Advanced Challenge Project: Solve an open-ended, complex {skill} problem.",
            "assessment": "Self-audit checklist covering advanced mastery indicators.",
        },
        {
            "phase_number": 5,
            "title": f"Capstone Project & Professional Application",
            "focus": "Portfolio synthesis, presentation, and next steps",
            "topics": [
                "Capstone scoping, execution, and iterative refinement",
                "Quality assurance, validation, and testing",
                "Presenting insights and documenting outcomes for stakeholders",
                "Continuous learning plan and career application",
            ],
            "exercises": [
                "Conduct a final review and polish of your capstone documentation.",
                "Prepare a 5-minute walkthrough explaining your design decisions and results.",
            ],
            "project": f"Portfolio Capstone: Production-ready {skill} project showcasing {start_level} to {target_level} growth.",
            "assessment": "Final milestone checklist: portfolio readiness, problem-solving depth, and clear communication.",
        },
    ]


def _generate_weekly_schedule(
    phases: List[Dict[str, Any]],
    duration_weeks: int,
    hours_per_week: float,
) -> List[Dict[str, Any]]:
    """Distribute phases and topics realistically across the requested weeks."""
    duration_weeks = max(1, int(duration_weeks))
    hours_per_week = max(1.0, float(hours_per_week))

    num_phases = len(phases)
    base_weeks_per_phase = duration_weeks // num_phases
    remainder = duration_weeks % num_phases

    # Assign week counts to each phase
    phase_week_counts: List[int] = []
    if duration_weeks < num_phases:
        # Compress into available weeks (some weeks cover >1 phase or phases merged)
        phase_week_counts = [1 if i < duration_weeks else 0 for i in range(num_phases)]
    else:
        for i in range(num_phases):
            phase_week_counts.append(base_weeks_per_phase + (1 if i < remainder else 0))

    schedule: List[Dict[str, Any]] = []
    current_week = 1

    if duration_weeks < num_phases:
        # Distribute all phases across fewer weeks cleanly
        for w in range(1, duration_weeks + 1):
            start_idx = math.floor((w - 1) * num_phases / duration_weeks)
            end_idx = math.floor(w * num_phases / duration_weeks)
            chunk = phases[start_idx:max(start_idx + 1, end_idx)]
            topics = [t for p in chunk for t in p["topics"]][:5]
            exercises = [e for p in chunk for e in p["exercises"]][:3]
            titles = " + ".join(p["title"] for p in chunk)
            schedule.append({
                "week": w,
                "phase": chunk[0]["phase_number"],
                "phase_title": titles,
                "topics": topics,
                "learning_objective": f"Complete core concepts and practical foundations for {titles}.",
                "practical_exercise": exercises[0] if exercises else "Complete hands-on practice.",
                "expected_outcome": f"Demonstrate working familiarity with Week {w} topics.",
                "estimated_hours": round(hours_per_week, 1),
                "hour_breakdown": {
                    "concept_study": round(hours_per_week * 0.45, 1),
                    "hands_on_practice": round(hours_per_week * 0.35, 1),
                    "review_and_assessment": round(hours_per_week * 0.20, 1),
                },
            })
        return schedule

    for phase, w_count in zip(phases, phase_week_counts):
        topics = phase.get("topics", [])
        exercises = phase.get("exercises", [])
        for local_w in range(w_count):
            # Slice topics across weeks in this phase
            if topics:
                t_per_week = max(1, math.ceil(len(topics) / w_count))
                t_start = local_w * t_per_week
                t_slice = topics[t_start:t_start + t_per_week]
                if not t_slice:
                    t_slice = [f"Consolidation & review of {phase['title']}"]
            else:
                t_slice = [phase["title"]]

            if local_w == w_count - 1:
                ex = f"{phase.get('project', 'Phase mini-project')} (Milestone Checkpoint)"
                outcome = f"Complete Phase {phase['phase_number']}: {phase['title']} and pass assessment."
            else:
                ex = exercises[local_w % len(exercises)] if exercises else "Guided practice exercises."
                outcome = f"Explain and apply: {', '.join(t_slice[:2])}."

            schedule.append({
                "week": current_week,
                "phase": phase["phase_number"],
                "phase_title": phase["title"],
                "topics": t_slice,
                "learning_objective": f"Master {phase['focus'].lower()} — focusing on {', '.join(t_slice[:2])}.",
                "practical_exercise": ex,
                "expected_outcome": outcome,
                "estimated_hours": round(hours_per_week, 1),
                "hour_breakdown": {
                    "concept_study": round(hours_per_week * 0.45, 1),
                    "hands_on_practice": round(hours_per_week * 0.35, 1),
                    "review_and_assessment": round(hours_per_week * 0.20, 1),
                },
            })
            current_week += 1

    return schedule


# ---------------------------------------------------------------------------
# Tool 1: LearningResourceSearchTool (Tavily Search API)
# ---------------------------------------------------------------------------

class LearningResourceSearchInput(BaseModel):
    query: str = Field(
        ...,
        description="Search query for learning resources (e.g., 'best online courses for Power BI beginner to advanced').",
    )
    skill_level: str = Field(
        default="all levels",
        description="Target level: beginner, intermediate, advanced, or all levels.",
    )
    max_results: int = Field(
        default=6,
        ge=1,
        le=10,
        description="Maximum number of verified web resources to return (1-10).",
    )


def _categorize_resource(url: str, title: str) -> str:
    text = f"{url} {title}".lower()
    if any(d in text for d in ("youtube.com", "youtu.be")):
        return "YouTube Tutorial / Video"
    if any(d in text for d in ("docs.", "documentation", "learn.microsoft.com", "developer.mozilla.org", "python.org/doc")):
        return "Official Documentation"
    if any(d in text for d in ("coursera", "edx", "udemy", "pluralsight", "datacamp", "udacity", "linkedin.com/learning", "khanacademy", "codecademy")):
        return "Online Course"
    if any(d in text for d in ("certification", "certificate", "credly", "exam", "pmi.org", "ascm.org")):
        return "Certification / Training Program"
    if any(d in text for d in ("github.com", "kaggle.com", "leetcode", "hackerrank")):
        return "Practical Material / Repository"
    return "Educational Website / Tutorial"


def _extract_platform(url: str) -> str:
    try:
        from urllib.parse import urlparse
        netloc = urlparse(url).netloc.lower()
        if netloc.startswith("www."):
            netloc = netloc[4:]
        return netloc or "Unknown Platform"
    except Exception:
        return "Unknown Platform"


class LearningResourceSearchTool(BaseTool):
    name: str = "LearningResourceSearchTool"
    description: str = (
        "Searches the live web using Tavily Search API to discover current, verified "
        "online courses, official documentation, tutorials, YouTube educational resources, "
        "and professional certifications for any skill or subject. Returns structured JSON "
        "with resource title, description, category, platform, verified URL, and relevance."
    )
    args_schema: Type[BaseModel] = LearningResourceSearchInput
    api_key: Optional[str] = None

    def _run(
        self,
        query: str,
        skill_level: str = "all levels",
        max_results: int = 6,
    ) -> str:
        key = self.api_key or os.getenv("TAVILY_API_KEY", "").strip()
        if not key:
            return json.dumps({
                "status": "unavailable",
                "message": (
                    "Tavily API key is not configured. External web resource research could not "
                    "be performed. Provide general AI-recommended resource categories clearly "
                    "marked as unverified recommendations without inventing URLs."
                ),
                "resources": [],
            }, indent=2)

        try:
            from tavily import TavilyClient

            client = TavilyClient(api_key=key)
            search_query = f"{query} {skill_level} course documentation tutorial".strip()
            response = client.search(
                query=search_query,
                search_depth="advanced",
                max_results=max(1, min(int(max_results), 10)),
                include_answer=False,
            )

            raw_results = response.get("results", []) if isinstance(response, dict) else []
            resources: List[Dict[str, Any]] = []
            for item in raw_results:
                url = item.get("url", "").strip()
                title = item.get("title", "Untitled Resource").strip()
                content = item.get("content", "").strip()
                score = item.get("score", None)
                resources.append({
                    "title": title,
                    "description": content[:320] + ("..." if len(content) > 320 else ""),
                    "category": _categorize_resource(url, title),
                    "platform": _extract_platform(url),
                    "url": url,
                    "relevance": (
                        f"Score: {score:.2f} (matches '{query}')"
                        if isinstance(score, (int, float))
                        else f"Relevant to '{query}' ({skill_level})"
                    ),
                })

            return json.dumps({
                "status": "success",
                "query": query,
                "skill_level": skill_level,
                "resource_count": len(resources),
                "resources": resources,
                "note": "All URLs above were returned directly by Tavily Search API.",
            }, indent=2)

        except Exception as exc:
            err_msg = str(exc)
            # Never leak API keys
            if key and key in err_msg:
                err_msg = err_msg.replace(key, "[REDACTED]")
            return json.dumps({
                "status": "error",
                "message": f"Tavily web search failed: {err_msg}. Proceed without invented URLs.",
                "resources": [],
            }, indent=2)


# ---------------------------------------------------------------------------
# Tool 2: LearningRoadmapGeneratorTool (Python)
# ---------------------------------------------------------------------------

class LearningRoadmapGeneratorInput(BaseModel):
    skill: str = Field(..., description="Name of the skill or subject to learn.")
    current_level: str = Field(
        default="Beginner",
        description="Starting knowledge level (e.g., Complete Beginner, Beginner, Intermediate).",
    )
    learning_objective: str = Field(
        default="Achieve practical proficiency",
        description="What the learner wants to achieve.",
    )
    hours_per_week: float = Field(
        default=8.0,
        ge=1.0,
        le=80.0,
        description="Available study hours per week.",
    )
    duration_weeks: int = Field(
        default=12,
        ge=1,
        le=104,
        description="Preferred learning duration in weeks.",
    )
    learning_preferences: str = Field(
        default="Balanced theory, hands-on exercises, and projects",
        description="Preferred style (e.g., project-based, video-first, reading, certification prep).",
    )
    target_level: str = Field(
        default="Advanced",
        description="Target proficiency level (e.g., Intermediate, Proficient, Advanced).",
    )


class LearningRoadmapGeneratorTool(BaseTool):
    name: str = "LearningRoadmapGeneratorTool"
    description: str = (
        "Generates a comprehensive, structured, and realistically sequenced learning roadmap "
        "in JSON format using Python. Produces learning overview, prerequisites, phased "
        "curriculum, week-by-week schedule with hour breakdowns, practical exercises, "
        "projects, assessments, and expected learning outcomes."
    )
    args_schema: Type[BaseModel] = LearningRoadmapGeneratorInput

    def _run(
        self,
        skill: str,
        current_level: str = "Beginner",
        learning_objective: str = "Achieve practical proficiency",
        hours_per_week: float = 8.0,
        duration_weeks: int = 12,
        learning_preferences: str = "Balanced theory, hands-on exercises, and projects",
        target_level: str = "Advanced",
    ) -> str:
        clean_skill = skill.strip()
        if not clean_skill:
            return json.dumps({"status": "error", "message": "Skill name cannot be empty."})

        start_lvl = _normalize_level(current_level)
        tgt_lvl = _normalize_level(target_level)
        hrs = max(1.0, min(float(hours_per_week), 80.0))
        weeks = max(1, min(int(duration_weeks), 104))
        total_hours = round(hrs * weeks, 1)

        phases = _build_default_phases(clean_skill, start_lvl, tgt_lvl)
        weekly_schedule = _generate_weekly_schedule(phases, weeks, hrs)

        prerequisites = [
            f"Basic digital literacy and willingness to practice {clean_skill} consistently ({hrs:g} hrs/week).",
            "Organized note-taking system and dedicated workspace for exercises and projects.",
        ]
        if "production planning" in clean_skill.lower():
            prerequisites.extend([
                "Basic mechanical engineering / manufacturing familiarity.",
                "Elementary spreadsheet skills (Excel formulas, tables, basic charts).",
            ])
        elif "python" in clean_skill.lower():
            prerequisites.extend([
                "Ability to install software and navigate folders on your computer.",
                "Logical thinking and basic high-school algebra.",
            ])

        projects = [
            {"phase": p["phase_number"], "title": p["project"]}
            for p in phases
        ]
        assessments = [
            {"phase": p["phase_number"], "milestone": p["assessment"]}
            for p in phases
        ]

        roadmap: Dict[str, Any] = {
            "status": "success",
            "overview": {
                "skill": clean_skill,
                "starting_proficiency": start_lvl,
                "target_proficiency": tgt_lvl,
                "learning_objective": learning_objective,
                "learning_preferences": learning_preferences,
                "estimated_duration_weeks": weeks,
                "hours_per_week": hrs,
                "total_estimated_hours": total_hours,
                "note": "All timelines and hours are realistic estimates, not guarantees.",
            },
            "prerequisites": prerequisites,
            "phases": phases,
            "weekly_schedule": weekly_schedule,
            "practical_projects": projects,
            "assessments_and_milestones": assessments,
            "final_learning_outcome": (
                f"Upon completing this estimated {weeks}-week ({total_hours:g}-hour) roadmap, "
                f"you should be able to independently apply {clean_skill} concepts at a "
                f"{tgt_lvl} level, deliver end-to-end practical projects, and solve real-world "
                f"problems aligned with your objective: '{learning_objective}'."
            ),
        }
        return json.dumps(roadmap, indent=2)


# ---------------------------------------------------------------------------
# Tool 3: RoadmapModificationTool (Python)
# ---------------------------------------------------------------------------

class RoadmapModificationInput(BaseModel):
    existing_roadmap_json: str = Field(
        ...,
        description="The JSON string of the previously generated learning roadmap to modify.",
    )
    modification_instruction: str = Field(
        ...,
        description="Natural-language summary of what should be changed.",
    )
    new_duration_weeks: Optional[int] = Field(
        default=None,
        ge=1,
        le=104,
        description="Optional new total duration in weeks.",
    )
    new_hours_per_week: Optional[float] = Field(
        default=None,
        ge=1.0,
        le=80.0,
        description="Optional new available study hours per week.",
    )
    new_starting_level: Optional[str] = Field(
        default=None,
        description="Optional updated starting proficiency level.",
    )
    new_target_level: Optional[str] = Field(
        default=None,
        description="Optional updated target proficiency level.",
    )
    topics_to_add: Optional[List[str]] = Field(
        default=None,
        description="Optional list of new topics to add.",
    )
    topics_to_remove: Optional[List[str]] = Field(
        default=None,
        description="Optional list of topics (or keywords) to remove.",
    )
    target_phase_number: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional phase number (1-indexed) to target when adding topics or projects.",
    )
    extra_projects: Optional[List[str]] = Field(
        default=None,
        description="Optional additional practical projects to include.",
    )
    remove_advanced_topics: bool = Field(
        default=False,
        description="Set to true to simplify/trim the final advanced phase topics.",
    )


class RoadmapModificationTool(BaseTool):
    name: str = "RoadmapModificationTool"
    description: str = (
        "Modifies an existing JSON learning roadmap based on user instructions. "
        "Supports changing duration, adjusting weekly study hours, changing difficulty level, "
        "adding/removing topics, adding practical projects, and automatically rebuilding "
        "the weekly learning schedule while preserving unaffected components."
    )
    args_schema: Type[BaseModel] = RoadmapModificationInput

    def _run(
        self,
        existing_roadmap_json: str,
        modification_instruction: str,
        new_duration_weeks: Optional[int] = None,
        new_hours_per_week: Optional[float] = None,
        new_starting_level: Optional[str] = None,
        new_target_level: Optional[str] = None,
        topics_to_add: Optional[List[str]] = None,
        topics_to_remove: Optional[List[str]] = None,
        target_phase_number: Optional[int] = None,
        extra_projects: Optional[List[str]] = None,
        remove_advanced_topics: bool = False,
    ) -> str:
        try:
            roadmap = json.loads(existing_roadmap_json)
            if not isinstance(roadmap, dict) or "overview" not in roadmap or "phases" not in roadmap:
                return json.dumps({
                    "status": "error",
                    "message": "Invalid existing roadmap JSON structure. Expected keys: 'overview', 'phases'.",
                })
        except json.JSONDecodeError as exc:
            return json.dumps({
                "status": "error",
                "message": f"Could not parse existing_roadmap_json: {exc}",
            })

        changes_applied: List[str] = []
        overview = roadmap["overview"]
        phases: List[Dict[str, Any]] = roadmap["phases"]

        # 1. Update levels
        if new_starting_level:
            overview["starting_proficiency"] = _normalize_level(new_starting_level)
            changes_applied.append(f"Updated starting proficiency to {overview['starting_proficiency']}.")
        if new_target_level:
            overview["target_proficiency"] = _normalize_level(new_target_level)
            changes_applied.append(f"Updated target proficiency to {overview['target_proficiency']}.")

        # 2. Remove topics if requested
        if topics_to_remove:
            lowered_remove = [t.strip().lower() for t in topics_to_remove if t.strip()]
            removed_count = 0
            for phase in phases:
                original = phase.get("topics", [])
                filtered = [
                    t for t in original
                    if not any(kw in t.lower() for kw in lowered_remove)
                ]
                removed_count += len(original) - len(filtered)
                phase["topics"] = filtered or [f"Core review of {phase['title']}"]
            changes_applied.append(f"Removed {removed_count} topic(s) matching {topics_to_remove}.")

        # 3. Optionally trim advanced phase topics
        if remove_advanced_topics and len(phases) > 2:
            last_phase = phases[-1]
            if len(last_phase.get("topics", [])) > 2:
                last_phase["topics"] = last_phase["topics"][:2]
            changes_applied.append("Simplified advanced topics to focus on core practical skills.")

        # 4. Add topics
        if topics_to_add:
            idx = 0
            if target_phase_number and 1 <= target_phase_number <= len(phases):
                idx = target_phase_number - 1
            elif len(phases) >= 2:
                idx = 1  # Default to Phase 2 if unspecified
            phases[idx].setdefault("topics", []).extend(topics_to_add)
            changes_applied.append(
                f"Added {len(topics_to_add)} topic(s) to Phase {phases[idx]['phase_number']}: {topics_to_add}."
            )

        # 5. Add extra practical projects
        if extra_projects:
            idx = (target_phase_number - 1) if (target_phase_number and 1 <= target_phase_number <= len(phases)) else len(phases) - 1
            phases[idx].setdefault("exercises", []).extend([f"Project: {p}" for p in extra_projects])
            roadmap.setdefault("practical_projects", []).extend(
                [{"phase": phases[idx]["phase_number"], "title": p} for p in extra_projects]
            )
            changes_applied.append(
                f"Added {len(extra_projects)} practical project(s) to Phase {phases[idx]['phase_number']}."
            )

        # 6. Update duration & hours/week
        weeks = int(new_duration_weeks) if new_duration_weeks else int(overview.get("estimated_duration_weeks", 12))
        hrs = float(new_hours_per_week) if new_hours_per_week else float(overview.get("hours_per_week", 8.0))

        if new_duration_weeks:
            changes_applied.append(
                f"Adjusted roadmap duration from {overview.get('estimated_duration_weeks')} weeks to {weeks} weeks."
            )
            overview["estimated_duration_weeks"] = weeks
        if new_hours_per_week:
            changes_applied.append(
                f"Adjusted weekly study availability from {overview.get('hours_per_week')} hrs/week to {hrs:g} hrs/week."
            )
            overview["hours_per_week"] = hrs

        overview["total_estimated_hours"] = round(weeks * hrs, 1)

        # 7. Rebuild weekly schedule cleanly
        roadmap["weekly_schedule"] = _generate_weekly_schedule(phases, weeks, hrs)
        roadmap["modification_summary"] = {
            "instruction": modification_instruction,
            "changes_applied": changes_applied or ["Refreshed weekly schedule to reflect requested adjustment."],
        }
        roadmap["final_learning_outcome"] = (
            f"Updated {weeks}-week ({overview['total_estimated_hours']:g}-hour) roadmap for "
            f"{overview['skill']} ({overview['starting_proficiency']} -> {overview['target_proficiency']}). "
            f"All timelines remain realistic estimates rather than guarantees."
        )
        roadmap["status"] = "success"
        return json.dumps(roadmap, indent=2)


def get_all_tools(tavily_api_key: Optional[str] = None) -> List[BaseTool]:
    """Instantiate and return the three CrewAI tools for the single agent."""
    return [
        LearningResourceSearchTool(api_key=tavily_api_key),
        LearningRoadmapGeneratorTool(),
        RoadmapModificationTool(),
    ]
