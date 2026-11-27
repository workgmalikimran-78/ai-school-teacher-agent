import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { createQuiz, generateQuizQuestions } from "../api/quizzes";
import { extractErrorMessage } from "../api/errors";
import { GRADE_LEVELS, type GradeLevel, type QuizQuestion } from "../types/quiz";

function emptyQuestion(): QuizQuestion {
  return { questionText: "", options: ["", ""], correctOptionIndex: 0 };
}

export function CreateQuizPage() {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [subject, setSubject] = useState("");
  const [gradeLevel, setGradeLevel] = useState<GradeLevel>(GRADE_LEVELS[0]);
  const [description, setDescription] = useState("");
  const [questions, setQuestions] = useState<QuizQuestion[]>([emptyQuestion()]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [topic, setTopic] = useState("");
  const [questionCount, setQuestionCount] = useState(5);
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);

  const updateQuestion = (index: number, updater: (question: QuizQuestion) => QuizQuestion) => {
    setQuestions((current) => current.map((q, i) => (i === index ? updater(q) : q)));
  };

  const addQuestion = () => setQuestions((current) => [...current, emptyQuestion()]);

  const removeQuestion = (index: number) =>
    setQuestions((current) => current.filter((_, i) => i !== index));

  const addOption = (questionIndex: number) =>
    updateQuestion(questionIndex, (q) => ({ ...q, options: [...q.options, ""] }));

  const removeOption = (questionIndex: number, optionIndex: number) =>
    updateQuestion(questionIndex, (q) => {
      const options = q.options.filter((_, i) => i !== optionIndex);
      const correctOptionIndex = q.correctOptionIndex >= options.length ? 0 : q.correctOptionIndex;
      return { ...q, options, correctOptionIndex };
    });

  const handleGenerate = async () => {
    setGenerateError(null);

    if (topic.trim() === "") {
      setGenerateError("Enter a topic for the AI to generate questions about.");
      return;
    }

    const hasManualContent = questions.some(
      (q) => q.questionText.trim() !== "" || q.options.some((o) => o.trim() !== ""),
    );
    if (hasManualContent) {
      const confirmed = window.confirm(
        "This will replace the questions below with AI-generated ones. Continue?",
      );
      if (!confirmed) return;
    }

    setGenerating(true);
    try {
      const result = await generateQuizQuestions({
        topic,
        gradeLevel,
        subject: subject.trim() === "" ? undefined : subject,
        questionCount,
      });
      setQuestions(result.questions);
      if (title.trim() === "") {
        setTitle(result.suggestedTitle);
      }
    } catch (err) {
      setGenerateError(extractErrorMessage(err, "Unable to generate questions. Please try again."));
    } finally {
      setGenerating(false);
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    for (const question of questions) {
      if (question.options.some((option) => option.trim() === "")) {
        setError("Every option must have text. Remove empty options before saving.");
        return;
      }
      if (question.options.length < 2) {
        setError("Every question needs at least 2 options.");
        return;
      }
    }

    setSubmitting(true);
    try {
      const quiz = await createQuiz({ title, subject, gradeLevel, description, questions });
      navigate(`/quizzes/${quiz.id}`);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to create quiz. Please try again."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-6 py-10">
      <h1 className="text-2xl font-semibold text-slate-900">Create Quiz</h1>
      <p className="mt-1 text-sm text-slate-500">Build a multiple-choice quiz for a specific grade level.</p>

      <form onSubmit={handleSubmit} className="mt-8 space-y-8">
        <div className="rounded-lg border border-slate-200 bg-white p-6 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="title" className="block text-sm font-medium text-slate-700">
                Title
              </label>
              <input
                id="title"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="subject" className="block text-sm font-medium text-slate-700">
                Subject
              </label>
              <input
                id="subject"
                required
                placeholder="e.g. Math, Science, English"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="gradeLevel" className="block text-sm font-medium text-slate-700">
                Class / Grade level
              </label>
              <select
                id="gradeLevel"
                value={gradeLevel}
                onChange={(e) => setGradeLevel(e.target.value as GradeLevel)}
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              >
                {GRADE_LEVELS.map((grade) => (
                  <option key={grade} value={grade}>
                    {grade}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="description" className="block text-sm font-medium text-slate-700">
              Description <span className="text-slate-400">(optional)</span>
            </label>
            <textarea
              id="description"
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-6 space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-indigo-900">Generate questions with AI</h2>
            <p className="mt-1 text-sm text-indigo-700">
              Give a topic and a number of questions, and the AI will draft grade-appropriate multiple-choice
              questions below — you can still edit or remove any of them before saving.
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-[1fr_auto]">
            <div>
              <label htmlFor="topic" className="block text-sm font-medium text-slate-700">
                Topic
              </label>
              <input
                id="topic"
                placeholder="e.g. Fractions, Photosynthesis, World War II"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="questionCount" className="block text-sm font-medium text-slate-700">
                Number of questions
              </label>
              <input
                id="questionCount"
                type="number"
                min={1}
                max={20}
                value={questionCount}
                onChange={(e) => setQuestionCount(Number(e.target.value))}
                className="mt-1 w-24 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          {generateError && <p className="text-sm text-red-600">{generateError}</p>}

          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-60"
          >
            {generating ? "Generating..." : "Generate Questions"}
          </button>
        </div>

        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900">Questions</h2>
            <button
              type="button"
              onClick={addQuestion}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              + Add question
            </button>
          </div>

          {questions.map((question, questionIndex) => (
            <div key={questionIndex} className="rounded-lg border border-slate-200 bg-white p-6 space-y-4">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1">
                  <label className="block text-sm font-medium text-slate-700">
                    Question {questionIndex + 1}
                  </label>
                  <input
                    required
                    value={question.questionText}
                    onChange={(e) =>
                      updateQuestion(questionIndex, (q) => ({ ...q, questionText: e.target.value }))
                    }
                    className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  />
                </div>
                {questions.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeQuestion(questionIndex)}
                    className="mt-6 text-sm font-medium text-red-600 hover:text-red-500"
                  >
                    Remove
                  </button>
                )}
              </div>

              <div className="space-y-2">
                <p className="text-sm font-medium text-slate-700">
                  Options <span className="text-slate-400">(select the correct answer)</span>
                </p>
                {question.options.map((option, optionIndex) => (
                  <div key={optionIndex} className="flex items-center gap-3">
                    <input
                      type="radio"
                      name={`correct-${questionIndex}`}
                      checked={question.correctOptionIndex === optionIndex}
                      onChange={() =>
                        updateQuestion(questionIndex, (q) => ({ ...q, correctOptionIndex: optionIndex }))
                      }
                      className="h-4 w-4 text-indigo-600"
                    />
                    <input
                      required
                      value={option}
                      placeholder={`Option ${optionIndex + 1}`}
                      onChange={(e) =>
                        updateQuestion(questionIndex, (q) => ({
                          ...q,
                          options: q.options.map((o, i) => (i === optionIndex ? e.target.value : o)),
                        }))
                      }
                      className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                    {question.options.length > 2 && (
                      <button
                        type="button"
                        onClick={() => removeOption(questionIndex, optionIndex)}
                        className="text-sm text-slate-400 hover:text-red-500"
                      >
                        &times;
                      </button>
                    )}
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() => addOption(questionIndex)}
                  className="text-sm font-medium text-indigo-600 hover:text-indigo-500"
                >
                  + Add option
                </button>
              </div>
            </div>
          ))}
        </div>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={submitting}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-60"
          >
            {submitting ? "Saving..." : "Save Quiz"}
          </button>
          <button
            type="button"
            onClick={() => navigate("/")}
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
