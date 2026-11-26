from typing import Literal

from pydantic import BaseModel, Field


class GuardrailViolation(BaseModel):
    rule: str
    severity: Literal["block", "warn"]
    detail: str


class GuardrailResult(BaseModel):
    passed: bool
    violations: list[GuardrailViolation] = Field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(violation.severity == "block" for violation in self.violations)

    @classmethod
    def ok(cls) -> "GuardrailResult":
        return cls(passed=True, violations=[])

    @classmethod
    def with_violations(cls, violations: list[GuardrailViolation]) -> "GuardrailResult":
        return cls(passed=not any(v.severity == "block" for v in violations), violations=violations)
