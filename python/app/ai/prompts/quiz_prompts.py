from dataclasses import dataclass

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage


@dataclass(frozen=True)
class QuizPromptVersion:
    version: str
    system_template: str

    def build_messages(
        self, topic: str, grade_level: str, subject: str, question_count: int, context_text: str | None = None
    ) -> list[BaseMessage]:
        system_text = self.system_template.format(grade_level=grade_level, subject=subject, question_count=question_count)
        if context_text:
            system_text += (
                "\n\nBase the questions on these approved curriculum excerpts where relevant:\n\n" + context_text
            )
        return [SystemMessage(content=system_text), HumanMessage(content=f"Create a quiz about: {topic}")]


QUIZ_PROMPT_V1 = QuizPromptVersion(
    version="quiz-v1",
    system_template=(
        "You are a K-12 {subject} teacher writing a multiple-choice quiz for a student in {grade_level}. "
        "Create exactly {question_count} questions. Each question must have 3-4 plausible options with "
        "exactly one correct answer. Keep the language grade-appropriate and the wrong options "
        "plausible, not silly. Avoid trick questions."
    ),
)

CURRENT_QUIZ_PROMPT = QUIZ_PROMPT_V1
