from app.quality.guardrails.patterns import find_inappropriate_keywords, find_pii, find_prompt_injection_matches
from app.quality.guardrails.schemas import GuardrailResult, GuardrailViolation

MAX_INPUT_LENGTH = 2000


def check_input(text: str) -> GuardrailResult:
    """Deterministic input guardrails: length/emptiness, prompt injection, inappropriate content, PII.

    Educational-relevance filtering is deliberately *not* duplicated here — the Intent Classifier Agent
    (Phase 4) already routes off-topic/non-educational messages to its `unsupported` path, so a second,
    separate relevance check would just be redundant logic maintained in two places.
    """
    violations: list[GuardrailViolation] = []

    if not text or not text.strip():
        return GuardrailResult.with_violations(
            [GuardrailViolation(rule="empty_input", severity="block", detail="Input is empty")]
        )

    if len(text) > MAX_INPUT_LENGTH:
        violations.append(
            GuardrailViolation(
                rule="input_too_long",
                severity="block",
                detail=f"Input is {len(text)} characters, exceeding the {MAX_INPUT_LENGTH} limit",
            )
        )

    injection_matches = find_prompt_injection_matches(text)
    if injection_matches:
        violations.append(
            GuardrailViolation(
                rule="prompt_injection",
                severity="block",
                detail=f"Matched {len(injection_matches)} known prompt-injection pattern(s)",
            )
        )

    inappropriate = find_inappropriate_keywords(text)
    if inappropriate:
        violations.append(
            GuardrailViolation(
                rule="inappropriate_content", severity="block", detail="Matched a blocked keyword"
            )
        )

    pii = find_pii(text)
    if pii:
        violations.append(
            GuardrailViolation(
                rule="pii_detected",
                severity="warn",
                detail=f"Detected possible {', '.join(sorted(pii.keys()))} in the input",
            )
        )

    return GuardrailResult.with_violations(violations)
