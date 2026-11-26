import json
from pathlib import Path
from typing import Any

from app.orchestration.agents.intent_classifier_agent import IntentClassifierAgent
from app.quality.evaluations.schemas import CaseResult, EvaluationReport


def load_dataset(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


async def run_routing_evaluation(dataset_path: Path, intent_classifier_agent: IntentClassifierAgent) -> EvaluationReport:
    """Agent routing accuracy — genuinely needs a real LLM call (classification quality is the whole
    point), so unlike the guardrail/retrieval evaluators this cannot be made deterministic. Only
    exercised by the `live_llm`-marked test; never runs in normal CI without a real API key.
    """
    dataset = load_dataset(dataset_path)
    results = []

    for case in dataset["cases"]:
        classification = await intent_classifier_agent.classify(case["message"])
        passed = classification.intent == case["expected_intent"]
        detail = "" if passed else f"expected '{case['expected_intent']}', got '{classification.intent}'"
        results.append(CaseResult(case_id=case["id"], passed=passed, detail=detail))

    passed_count = sum(1 for r in results if r.passed)
    return EvaluationReport(
        dataset_version=dataset["version"], total_cases=len(results), passed_cases=passed_count, results=results
    )
