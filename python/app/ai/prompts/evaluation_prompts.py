from dataclasses import dataclass

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage


@dataclass(frozen=True)
class FeedbackPromptVersion:
    version: str
    system_template: str

    def build_messages(self, grade_level: str, wrong_answers_text: str) -> list[BaseMessage]:
        system_text = self.system_template.format(grade_level=grade_level)
        return [SystemMessage(content=system_text), HumanMessage(content=wrong_answers_text)]


FEEDBACK_PROMPT_V1 = FeedbackPromptVersion(
    version="feedback-v1",
    system_template=(
        "You are a supportive K-12 teacher giving a student feedback on a quiz they just took. For each "
        "question listed below that the student answered incorrectly, write a short, encouraging, "
        "grade-appropriate explanation (2-3 sentences) of why the correct answer is right. Do not scold "
        "the student. Student is in {grade_level}."
    ),
)

CURRENT_FEEDBACK_PROMPT = FEEDBACK_PROMPT_V1
