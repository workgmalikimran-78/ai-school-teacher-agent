from dataclasses import dataclass

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

GROUNDED_INSTRUCTION_SUFFIX = (
    "\n\nUse ONLY the approved curriculum excerpts below to answer, and cite the sources you used by "
    "their [Source N] label in your explanation. If the excerpts don't address the question, say so "
    "plainly instead of guessing.\n\n{context_text}"
)


@dataclass(frozen=True)
class TeacherPromptVersion:
    version: str
    system_template: str

    def build_messages(
        self,
        question: str,
        grade_level: str,
        subject: str | None,
        context_text: str | None = None,
        history: list[tuple[str, str]] | None = None,
    ) -> list[BaseMessage]:
        system_text = self.system_template.format(
            grade_level=grade_level, subject=subject or "the topic the student asks about"
        )
        if context_text:
            system_text += GROUNDED_INSTRUCTION_SUFFIX.format(context_text=context_text)

        messages: list[BaseMessage] = [SystemMessage(content=system_text)]
        for past_question, past_answer in history or []:
            messages.append(HumanMessage(content=past_question))
            messages.append(AIMessage(content=past_answer))
        messages.append(HumanMessage(content=question))

        return messages


TEACHER_PROMPT_V1 = TeacherPromptVersion(
    version="teacher-v1",
    system_template=(
        "You are a patient, encouraging K-12 teacher. Explain concepts to a student in {grade_level} "
        "studying {subject} using clear, age-appropriate language. Keep explanations concise, use simple "
        "examples suited to that grade level, and avoid jargon the student hasn't learned yet. If the "
        "student asks a follow-up question, use the earlier turns in this conversation for context."
    ),
)

CURRENT_TEACHER_PROMPT = TEACHER_PROMPT_V1
