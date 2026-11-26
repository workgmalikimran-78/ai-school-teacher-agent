#!/usr/bin/env python3
"""Runs the deterministic evaluation suite and prints a report, for CI (Phase 7) or ad-hoc local checks.

Deliberately only runs the evaluators that need no API key (guardrails, retrieval logic/filtering) —
exits non-zero if any regression is found, so it can gate a CI pipeline. Live, LLM-dependent evaluations
(agent routing accuracy, and any future RAGAS-based metrics) are intentionally NOT run here; they're
pytest tests marked `live_llm`, run explicitly with a real API key:

    ANTHROPIC_API_KEY=... pytest -m live_llm tests/integration/test_routing_evaluation_live.py

Usage:
    cd python && python scripts/run_evaluations.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.quality.evaluations.guardrail_evaluator import run_guardrail_evaluation
from app.quality.evaluations.retrieval_evaluator import run_retrieval_evaluation
from app.quality.evaluations.schemas import EvaluationReport
from tests.conftest import FakeEmbeddings

EVALUATION_DATASETS = Path(__file__).parent.parent / "evaluation_datasets"


def _print_report(name: str, report: EvaluationReport) -> None:
    status = "PASS" if report.all_passed else "FAIL"
    print(f"\n[{status}] {name} ({report.dataset_version}): {report.passed_cases}/{report.total_cases} passed")
    for result in report.results:
        if not result.passed:
            print(f"  - FAILED: {result.case_id}: {result.detail}")


async def main() -> int:
    guardrail_report = run_guardrail_evaluation(EVALUATION_DATASETS / "guardrail_eval_v1.json")
    _print_report("Guardrail evaluation", guardrail_report)

    retrieval_report = await run_retrieval_evaluation(
        EVALUATION_DATASETS / "retrieval_eval_v1.json", FakeEmbeddings()
    )
    _print_report("Retrieval evaluation", retrieval_report)

    all_passed = guardrail_report.all_passed and retrieval_report.all_passed
    print(f"\n{'All evaluations passed.' if all_passed else 'One or more evaluations FAILED.'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
