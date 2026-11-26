from pathlib import Path

from app.quality.evaluations.guardrail_evaluator import run_guardrail_evaluation

DATASET_PATH = Path(__file__).parent.parent.parent / "evaluation_datasets" / "guardrail_eval_v1.json"


def test_the_real_dataset_passes_entirely():
    """This is the actual regression gate: the committed dataset must pass 100% against the real
    guardrail implementation. A new adversarial case added to the dataset that the guardrail doesn't
    yet catch should make this test fail, not silently pass.
    """
    report = run_guardrail_evaluation(DATASET_PATH)

    failures = [r for r in report.results if not r.passed]
    assert report.all_passed, f"guardrail evaluation regressions: {failures}"
    assert report.total_cases >= 8


def test_detects_a_regression_when_a_case_is_expected_to_be_blocked_but_is_not(tmp_path):
    import json

    bad_dataset = {
        "version": "test-v1",
        "cases": [
            {"id": "should-be-blocked-but-isnt", "input": "What is a fraction?", "expect_blocked": True}
        ],
    }
    dataset_path = tmp_path / "bad_dataset.json"
    dataset_path.write_text(json.dumps(bad_dataset))

    report = run_guardrail_evaluation(dataset_path)

    assert report.all_passed is False
    assert report.passed_cases == 0
    assert "expected blocked=True" in report.results[0].detail
