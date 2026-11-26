import structlog
from langchain_core.runnables import Runnable

from app.ai.prompts.evaluation_prompts import CURRENT_FEEDBACK_PROMPT, FeedbackPromptVersion
from app.ai.schemas import GeneratedQuizQuestion, QuestionFeedback, QuizEvaluationResult

logger = structlog.get_logger(__name__)


def _format_wrong_answers(wrong: list[tuple[GeneratedQuizQuestion, int]]) -> str:
    parts = []
    for question, submitted_index in wrong:
        submitted_text = (
            question.options[submitted_index] if 0 <= submitted_index < len(question.options) else "(no answer)"
        )
        correct_text = question.options[question.correct_option_index]
        parts.append(
            f"Question: {question.question_text}\n"
            f"Student answered: {submitted_text}\n"
            f"Correct answer: {correct_text}"
        )
    return "\n\n".join(parts)


class EvaluationAgent:
    """Scores a submitted set of MCQ answers and explains the wrong ones.

    Scoring is deterministic (objective MCQ correctness needs no LLM judgment). The LLM is only used to
    generate a grade-appropriate explanation for each question the student got wrong, batched into a
    single call rather than one call per wrong answer.
    """

    def __init__(
        self, structured_model: Runnable, prompt_version: FeedbackPromptVersion = CURRENT_FEEDBACK_PROMPT
    ) -> None:
        self._structured_model = structured_model
        self._prompt_version = prompt_version

    async def evaluate(
        self, questions: list[GeneratedQuizQuestion], submitted_answers: list[int], grade_level: str
    ) -> QuizEvaluationResult:
        if len(questions) != len(submitted_answers):
            raise ValueError("submitted_answers must have exactly one entry per question")

        wrong: list[tuple[GeneratedQuizQuestion, int]] = []
        feedback: list[QuestionFeedback | None] = [None] * len(questions)

        for index, (question, submitted) in enumerate(zip(questions, submitted_answers)):
            if submitted == question.correct_option_index:
                feedback[index] = QuestionFeedback(
                    question_text=question.question_text,
                    is_correct=True,
                    explanation="Correct!",
                    topic=question.topic,
                )
            else:
                wrong.append((question, submitted))

        explanations_by_question: dict[str, str] = {}
        if wrong:
            messages = self._prompt_version.build_messages(grade_level, _format_wrong_answers(wrong))
            result = await self._structured_model.ainvoke(messages)
            explanations = result["parsed"].items
            explanations_by_question = {item.question_text: item.explanation for item in explanations}

            raw_message = result.get("raw")
            usage = getattr(raw_message, "usage_metadata", None) if raw_message is not None else None
            logger.info(
                "evaluation_agent_llm_call",
                prompt_version=self._prompt_version.version,
                wrong_answer_count=len(wrong),
                input_tokens=usage.get("input_tokens") if usage else None,
                output_tokens=usage.get("output_tokens") if usage else None,
                total_tokens=usage.get("total_tokens") if usage else None,
            )

        for index, question in enumerate(questions):
            if feedback[index] is None:
                explanation = explanations_by_question.get(
                    question.question_text, f"The correct answer was: {question.options[question.correct_option_index]}"
                )
                feedback[index] = QuestionFeedback(
                    question_text=question.question_text, is_correct=False, explanation=explanation, topic=question.topic
                )

        score = sum(1 for item in feedback if item and item.is_correct)
        return QuizEvaluationResult(score=score, total=len(questions), feedback=[item for item in feedback if item])
