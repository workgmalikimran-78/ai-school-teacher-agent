from pathlib import Path

import pytest

from app.orchestration.agents.rag_agent import RetrievedChunk
from app.quality.evaluations.retrieval_evaluator import _evaluate_query, run_retrieval_evaluation
from tests.conftest import FakeEmbeddings

DATASET_PATH = Path(__file__).parent.parent.parent / "evaluation_datasets" / "retrieval_eval_v1.json"


@pytest.mark.asyncio
async def test_the_real_dataset_passes_entirely():
    report = await run_retrieval_evaluation(DATASET_PATH, FakeEmbeddings())

    failures = [r for r in report.results if not r.passed]
    assert report.all_passed, f"retrieval evaluation regressions: {failures}"
    assert report.total_cases == 3


class FakeRagAgent:
    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self.chunks = chunks

    async def retrieve(self, query, grade_level, subject=None):
        return self.chunks


def _chunk(document_id: str) -> RetrievedChunk:
    return RetrievedChunk(
        content="...", document_id=document_id, source=None, chapter=None, topic=None, page_number=None, score=0.1
    )


@pytest.mark.asyncio
async def test_evaluate_query_fails_when_a_forbidden_document_is_retrieved():
    """Proves the evaluator itself actually catches a grade-isolation violation, not just that the real
    system happens not to produce one (see `test_the_real_dataset_passes_entirely` for that).
    """
    agent = FakeRagAgent([_chunk("doc-a"), _chunk("doc-forbidden")])
    query_case = {
        "id": "leaky-query",
        "query": "fractions",
        "grade_level": "Grade 5",
        "subject": "Math",
        "expected_document_ids": ["doc-a"],
        "must_not_include_document_ids": ["doc-forbidden"],
    }

    result = await _evaluate_query(agent, query_case)

    assert result.passed is False
    assert "forbidden" in result.detail


@pytest.mark.asyncio
async def test_evaluate_query_fails_when_an_expected_document_is_missing():
    agent = FakeRagAgent([_chunk("doc-unrelated")])
    query_case = {
        "id": "missing-expected",
        "query": "fractions",
        "grade_level": "Grade 5",
        "subject": "Math",
        "expected_document_ids": ["doc-a"],
    }

    result = await _evaluate_query(agent, query_case)

    assert result.passed is False
    assert "missing" in result.detail


@pytest.mark.asyncio
async def test_evaluate_query_passes_when_all_expected_documents_are_retrieved():
    agent = FakeRagAgent([_chunk("doc-a"), _chunk("doc-b")])
    query_case = {
        "id": "good-query",
        "query": "fractions",
        "grade_level": "Grade 5",
        "subject": "Math",
        "expected_document_ids": ["doc-a"],
    }

    result = await _evaluate_query(agent, query_case)

    assert result.passed is True
