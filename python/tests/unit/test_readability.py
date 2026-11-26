from app.quality.guardrails.readability import estimate_reading_grade_level, parse_target_grade


def test_parse_target_grade_extracts_number():
    assert parse_target_grade("Grade 5") == 5
    assert parse_target_grade("Grade 12") == 12


def test_parse_target_grade_returns_none_when_no_number():
    assert parse_target_grade("Kindergarten") is None


def test_estimate_reading_grade_level_returns_none_for_empty_text():
    assert estimate_reading_grade_level("") is None
    assert estimate_reading_grade_level("   ") is None


def test_estimate_reading_grade_level_scores_simple_text_lower_than_complex_text():
    simple = "The cat sat on the mat. It was a big cat. The cat was happy."
    complex_text = (
        "The mitochondria facilitates cellular respiration through oxidative phosphorylation "
        "mechanisms involving electrochemical gradients."
    )

    simple_score = estimate_reading_grade_level(simple)
    complex_score = estimate_reading_grade_level(complex_text)

    assert simple_score < complex_score
