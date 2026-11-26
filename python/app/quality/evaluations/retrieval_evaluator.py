import json
from pathlib import Path
from typing import Any

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.orchestration.agents.rag_agent import RagAgent, RagRetriever
from app.quality.evaluations.schemas import CaseResult, EvaluationReport


def load_dataset(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def _build_corpus_store(corpus: list[dict[str, Any]], embeddings: Embeddings) -> Chroma:
    store = Chroma(
        collection_name="retrieval-eval", embedding_function=embeddings, client=chromadb.EphemeralClient()
    )
    documents = [
        Document(
            page_content=item["content"],
            metadata={
                "document_id": item["document_id"],
                "grade_level": item["grade_level"],
                "subject": item["subject"],
                "source": item.get("source"),
            },
        )
        for item in corpus
    ]
    store.add_documents(documents)
    return store


async def _evaluate_query(rag_agent: RagRetriever, query_case: dict[str, Any]) -> CaseResult:
    chunks = await rag_agent.retrieve(
        query_case["query"], grade_level=query_case["grade_level"], subject=query_case.get("subject")
    )
    retrieved_ids = {chunk.document_id for chunk in chunks}
    expected_ids = set(query_case["expected_document_ids"])
    forbidden_ids = set(query_case.get("must_not_include_document_ids", []))

    leaked = retrieved_ids & forbidden_ids
    if leaked:
        return CaseResult(
            case_id=query_case["id"], passed=False, detail=f"retrieved forbidden document(s): {sorted(leaked)}"
        )

    recalled = retrieved_ids & expected_ids
    recall = len(recalled) / len(expected_ids) if expected_ids else 1.0
    precision = len(recalled) / len(retrieved_ids) if retrieved_ids else 0.0

    if recall < 1.0:
        missing = expected_ids - retrieved_ids
        return CaseResult(
            case_id=query_case["id"],
            passed=False,
            detail=f"recall={recall:.2f} precision={precision:.2f}, missing: {sorted(missing)}",
        )

    return CaseResult(case_id=query_case["id"], passed=True, detail=f"recall={recall:.2f} precision={precision:.2f}")


async def run_retrieval_evaluation(dataset_path: Path, embeddings: Embeddings) -> EvaluationReport:
    """Deterministic context precision/recall against a small, self-contained known corpus. Evaluates
    retrieval/metadata-filtering *logic* correctness — pass real embeddings (requires an API key) to also
    evaluate semantic retrieval quality; the `FakeEmbeddings` test double only proves the plumbing works.
    """
    dataset = load_dataset(dataset_path)
    store = _build_corpus_store(dataset["corpus"], embeddings)
    rag_agent = RagAgent(store, top_k=10)

    results = [await _evaluate_query(rag_agent, query_case) for query_case in dataset["queries"]]
    passed = sum(1 for r in results if r.passed)

    return EvaluationReport(
        dataset_version=dataset["version"], total_cases=len(results), passed_cases=passed, results=results
    )
