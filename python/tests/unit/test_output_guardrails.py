from app.ai.schemas import RagCitation
from app.quality.guardrails.output_guardrails import check_output, verify_citations


def test_check_output_passes_clean_grade_appropriate_text():
    result = check_output("A fraction is a part of a whole. For example, one half is 1/2.", grade_level="Grade 3")

    assert result.passed is True
    assert result.blocked is False


def test_check_output_blocks_harmful_content():
    result = check_output("You're a fucking idiot for asking that.")

    assert result.blocked is True
    assert any(v.rule == "harmful_content" for v in result.violations)


def test_check_output_blocks_pii_leakage():
    result = check_output("You can reach your teacher at jane.doe@example.com for more help.")

    assert result.blocked is True
    assert any(v.rule == "pii_leakage" for v in result.violations)


def test_check_output_warns_on_reading_level_far_above_grade():
    dense_text = (
        "The mitochondria facilitates cellular respiration through oxidative phosphorylation mechanisms "
        "involving electrochemical gradients across semipermeable membranes."
    )
    result = check_output(dense_text, grade_level="Grade 1")

    assert result.passed is True  # warn, not block
    assert any(v.rule == "reading_level_too_high" and v.severity == "warn" for v in result.violations)


def test_check_output_flags_citation_mismatch():
    citations = [RagCitation(document_id="doc-not-retrieved", source="Unknown")]
    result = check_output("Some explanation.", citations=citations, retrieved_document_ids={"doc-1", "doc-2"})

    assert result.blocked is True
    assert any(v.rule == "citation_mismatch" for v in result.violations)


def test_verify_citations_passes_when_all_citations_were_retrieved():
    citations = [RagCitation(document_id="doc-1"), RagCitation(document_id="doc-2")]

    assert verify_citations(citations, {"doc-1", "doc-2", "doc-3"}) is True


def test_verify_citations_fails_when_a_citation_was_not_retrieved():
    citations = [RagCitation(document_id="doc-1"), RagCitation(document_id="doc-unknown")]

    assert verify_citations(citations, {"doc-1", "doc-2"}) is False
