from pydantic import BaseModel


class CaseResult(BaseModel):
    case_id: str
    passed: bool
    detail: str = ""


class EvaluationReport(BaseModel):
    dataset_version: str
    total_cases: int
    passed_cases: int
    results: list[CaseResult]

    @property
    def pass_rate(self) -> float:
        return self.passed_cases / self.total_cases if self.total_cases else 0.0

    @property
    def all_passed(self) -> bool:
        return self.passed_cases == self.total_cases
