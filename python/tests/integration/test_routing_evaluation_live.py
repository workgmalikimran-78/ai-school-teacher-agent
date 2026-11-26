"""Agent routing accuracy evaluation — genuinely needs a real LLM.

Skipped automatically unless an API key for the configured provider is set, same pattern as
tests/integration/test_teacher_live.py. Run explicitly with:
    ANTHROPIC_API_KEY=... pytest -m live_llm tests/integration/test_routing_evaluation_live.py
"""

import os
from pathlib import Path

import pytest

from app.ai.llm_factory import get_chat_model
from app.ai.schemas import IntentClassification
from app.core.config import get_settings
from app.orchestration.agents.intent_classifier_agent import IntentClassifierAgent
from app.quality.evaluations.routing_evaluator import run_routing_evaluation

DATASET_PATH = Path(__file__).parent.parent.parent / "evaluation_datasets" / "intent_routing_eval_v1.json"

_settings = get_settings()
_required_env_var = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google_genai": "GOOGLE_API_KEY",
}.get(_settings.llm_provider)


@pytest.mark.live_llm
@pytest.mark.skipif(
    not _required_env_var or not os.environ.get(_required_env_var),
    reason="No API key configured for the active LLM provider; set it to run this live evaluation.",
)
@pytest.mark.asyncio
async def test_intent_classifier_routes_the_evaluation_dataset_correctly():
    chat_model = get_chat_model(_settings)
    agent = IntentClassifierAgent(chat_model.with_structured_output(IntentClassification, include_raw=True))

    report = await run_routing_evaluation(DATASET_PATH, agent)

    failures = [r for r in report.results if not r.passed]
    assert report.pass_rate >= 0.8, f"routing accuracy below threshold: {failures}"
