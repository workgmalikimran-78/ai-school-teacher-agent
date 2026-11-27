import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getQuiz } from "../api/quizzes";
import { extractErrorMessage } from "../api/errors";
import type { Quiz } from "../types/quiz";

const OPTION_LETTERS = ["A", "B", "C", "D", "E", "F"];

export function QuizPrintPage() {
  const { quizId } = useParams<{ quizId: string }>();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!quizId) return;
    getQuiz(quizId)
      .then(setQuiz)
      .catch((err) => setError(extractErrorMessage(err, "Unable to load this quiz.")))
      .finally(() => setLoading(false));
  }, [quizId]);

  if (loading) {
    return <p className="mx-auto max-w-3xl px-6 py-10 text-sm text-slate-500">Loading...</p>;
  }

  if (error || !quiz) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-10">
        <p className="text-sm text-red-600">{error ?? "Quiz not found."}</p>
        <Link to="/" className="mt-4 inline-block text-sm font-medium text-indigo-600 hover:text-indigo-500">
          Back to dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-6 py-10 print:max-w-none print:px-0 print:py-0">
      <div className="flex items-center justify-between print:hidden">
        <Link to={`/quizzes/${quiz.id}`} className="text-sm font-medium text-indigo-600 hover:text-indigo-500">
          &larr; Back to quiz
        </Link>
        <button
          type="button"
          onClick={() => window.print()}
          className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
        >
          Print / Save as PDF
        </button>
      </div>

      <p className="mt-6 text-xs text-amber-700 print:hidden">
        This is the student-facing worksheet — correct answers are never shown here, on screen or when
        printed.
      </p>

      <div className="mt-8 border-b border-slate-300 pb-4 print:mt-0">
        <h1 className="text-xl font-semibold text-slate-900">{quiz.title}</h1>
        <p className="mt-1 text-sm text-slate-600">
          {quiz.subject} &middot; {quiz.gradeLevel}
        </p>
        <div className="mt-4 flex gap-10 text-sm text-slate-700">
          <p>Name: ________________________</p>
          <p>Date: ______________</p>
        </div>
      </div>

      <div className="mt-8 space-y-8">
        {quiz.questions.map((question, index) => (
          <div key={question.id ?? index} className="break-inside-avoid">
            <p className="font-medium text-slate-900">
              {index + 1}. {question.questionText}
            </p>
            <ul className="mt-3 space-y-2 pl-1">
              {question.options.map((option, optionIndex) => (
                <li key={optionIndex} className="flex items-baseline gap-2 text-sm text-slate-800">
                  <span className="font-medium">{OPTION_LETTERS[optionIndex] ?? optionIndex + 1}.</span>
                  <span>{option}</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
