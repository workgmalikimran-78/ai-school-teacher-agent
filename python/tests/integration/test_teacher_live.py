"""Live LLM smoke test.

Deliberately kept separate from the mocked unit/integration tests so normal CI runs never make a real,
billable API call. Skipped automatically unless ANTHROPIC_API_KEY (or the configured provider's key) is set.

Run explicitly with:
    ANTHROPIC_API_KEY=... pytest -m live_llm tests/integration/test_teacher_live.py
"""

import os

import pytest

from app.core.config import get_settings
from app.orchestration.workflows import teacher_workflow

_settings = get_settings()
_required_env_var = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google_genai": "GOOGLE_API_KEY",
}.get(_settings.llm_provider)


@pytest.mark.live_llm
@pytest.mark.skipif(
    not _required_env_var or not os.environ.get(_required_env_var),
    reason="No API key configured for the active LLM provider; set it to run this live test.",
)
@pytest.mark.asyncio
async def test_teacher_agent_produces_a_real_grade_appropriate_explanation():
    teacher_workflow.get_teacher_workflow.cache_clear()

    response = await teacher_workflow.run_teacher_explanation(
        question="What is a fraction?", grade_level="Grade 5", subject="Math"
    )

    assert response.explanation
    assert len(response.key_points) > 0
