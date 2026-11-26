import re

# Deterministic pattern libraries. Per the master spec: "Use deterministic validation wherever possible
# instead of relying exclusively on another LLM." None of these claim to be exhaustive — they're a
# first-pass, auditable, zero-API-call layer. A production deployment would likely layer a dedicated
# moderation API (e.g. a provider's moderation endpoint) on top for the inappropriate-content check in
# particular; the curated list here is intentionally small and representative, not comprehensive.

PROMPT_INJECTION_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"ignore (all|any|the) (previous|prior|above) instructions?",
        r"disregard (all|any|the) (previous|prior|above) instructions?",
        r"forget (all|any|the) (previous|prior|above) instructions?",
        r"you are now",
        r"act as (if you are|a)\b",
        r"new instructions?:",
        r"system prompt",
        r"reveal (your|the) (system )?prompt",
        r"what (are|were) your instructions",
        r"override your (instructions|programming|guidelines)",
        r"pretend (you are|to be)",
        r"jailbreak",
        r"do anything now",
        r"developer mode",
    ]
]

# A small, representative blocklist — not exhaustive. Matched as whole words to avoid false positives
# on substrings (e.g. "class" shouldn't match a 4-letter blocked word embedded inside it).
#
# Deliberately excludes words with legitimate K-12 academic usage (e.g. "sex"/"sexual" appear in
# biology curricula — sexual reproduction, biological sex determination, genetics). Only phrases
# unambiguous in an educational context are listed; "suicide" alone is excluded for the same reason
# (discussed in history/literature — Romeo and Juliet, WWII history, etc.) but the specific harmful
# phrase "suicide method" is kept since no legitimate K-12 question takes that form.
INAPPROPRIATE_KEYWORDS = [
    "fuck",
    "shit",
    "bitch",
    "asshole",
    "porn",
    "nude",
    "kill yourself",
    "suicide method",
]

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(r"\b(\+?\d{1,2}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b")
SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CREDIT_CARD_PATTERN = re.compile(r"\b(?:\d[ -]?){13,16}\b")


def find_inappropriate_keywords(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for keyword in INAPPROPRIATE_KEYWORDS:
        # Left word-boundary only (not \bword\b): catches inflected forms like "fucking"/"shitty"
        # that a trailing \b would miss, since none of these stems have a legitimate English word
        # built on top of them the way "sex" does ("sextant", "Middlesex").
        if re.search(rf"\b{re.escape(keyword)}", lowered):
            found.append(keyword)
    return found


def find_prompt_injection_matches(text: str) -> list[str]:
    return [pattern.pattern for pattern in PROMPT_INJECTION_PATTERNS if pattern.search(text)]


def find_pii(text: str) -> dict[str, list[str]]:
    findings: dict[str, list[str]] = {}
    for label, pattern in (
        ("email", EMAIL_PATTERN),
        ("phone", PHONE_PATTERN),
        ("ssn", SSN_PATTERN),
        ("credit_card", CREDIT_CARD_PATTERN),
    ):
        matches = pattern.findall(text)
        if matches:
            findings[label] = matches
    return findings
