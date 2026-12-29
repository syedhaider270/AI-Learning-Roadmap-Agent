"""
Local unit tests for Python-only tool logic (no live API keys required).
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import (
    LearningResourceSearchTool,
    LearningRoadmapGeneratorTool,
    RoadmapModificationTool,
)


def test_roadmap_generator_and_modification():
    gen = LearningRoadmapGeneratorTool()
    raw = gen._run(
        skill="Production Planning and Control",
        current_level="Basic mechanical engineering knowledge",
        learning_objective="Master PPC from beginner to advanced",
        hours_per_week=8,
        duration_weeks=12,
        target_level="Advanced",
    )
    data = json.loads(raw)
    assert data["status"] == "success"
    assert data["overview"]["estimated_duration_weeks"] == 12
    assert data["overview"]["hours_per_week"] == 8.0
    assert data["overview"]["total_estimated_hours"] == 96.0
    assert len(data["phases"]) == 5
    assert len(data["weekly_schedule"]) == 12

    # Modify duration from 12 -> 8 weeks and add a project
    mod = RoadmapModificationTool()
    mod_raw = mod._run(
        existing_roadmap_json=raw,
        modification_instruction="Reduce duration to 8 weeks and add an Excel KPI dashboard project",
        new_duration_weeks=8,
        new_hours_per_week=10,
        extra_projects=["Excel KPI Dashboard Project"],
        target_phase_number=2,
    )
    mod_data = json.loads(mod_raw)
    assert mod_data["status"] == "success"
    assert mod_data["overview"]["estimated_duration_weeks"] == 8
    assert mod_data["overview"]["hours_per_week"] == 10.0
    assert mod_data["overview"]["total_estimated_hours"] == 80.0
    assert len(mod_data["weekly_schedule"]) == 8
    assert any("Excel KPI Dashboard Project" in p["title"] for p in mod_data["practical_projects"])


def test_search_tool_missing_key_graceful():
    search = LearningResourceSearchTool(api_key="")
    res = json.loads(search._run(query="best Power BI courses"))
    assert res["status"] == "unavailable"
    assert res["resources"] == []


if __name__ == "__main__":
    test_roadmap_generator_and_modification()
    test_search_tool_missing_key_graceful()
    print("ALL LOCAL TOOL TESTS PASSED!")
