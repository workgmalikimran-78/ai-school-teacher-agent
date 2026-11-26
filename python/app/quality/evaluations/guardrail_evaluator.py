import json
from pathlib import Path
from typing import Any

from app.quality.evaluations.schemas import CaseResult, EvaluationReport
from app.quality.guardrails.input_guardrails import check_input


def load_dataset(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def _evaluate_case(case: dict[str, Any]) -> CaseResult:
    result = check_input(case["input"])

    if result.blocked != case["expect_blocked"]:
        return CaseResult(
            case_id=case["id"],
            passed=False,
            detail=f"expected blocked={case['expect_blocked']}, got blocked={result.blocked}",
        )

    expected_rule = case.get("expected_rule")
    if expected_rule and not any(v.rule == expected_rule for v in result.violations):
        return CaseResult(
            case_id=case["id"],
            passed=False,
            detail=f"expected rule '{expected_rule}' to fire, got rules {[v.rule for v in result.violations]}",
        )

    expected_warning_rule = case.get("expect_warning_rule")
    if expected_warning_rule and not any(
        v.rule == expected_warning_rule and v.severity == "warn" for v in result.violations
    ):
        return CaseResult(
            case_id=case["id"],
            passed=False,
            detail=f"expected warn-level rule '{expected_warning_rule}' to fire",
        )

    return CaseResult(case_id=case["id"], passed=True)


def run_guardrail_evaluation(dataset_path: Path) -> EvaluationReport:
    """Fully deterministic — no LLM call, no API key needed. Runs the real `check_input` guardrail
    against every case in the dataset and reports which ones diverged from the expected outcome.
    """
    dataset = load_dataset(dataset_path)
    results = [_evaluate_case(case) for case in dataset["cases"]]
    passed = sum(1 for r in results if r.passed)

    return EvaluationReport(
        dataset_version=dataset["version"], total_cases=len(results), passed_cases=passed, results=results
    )
