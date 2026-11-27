import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { deleteQuiz, getQuiz } from "../api/quizzes";
import { extractErrorMessage } from "../api/errors";
import type { Quiz } from "../types/quiz";

export function QuizDetailPage() {
  const { quizId } = useParams<{ quizId: string }>();
  const navigate = useNavigate();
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

  const handleDelete = async () => {
    if (!quiz || !window.confirm("Delete this quiz? This cannot be undone.")) return;
    await deleteQuiz(quiz.id);
    navigate("/");
  };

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
    <div className="mx-auto max-w-3xl px-6 py-10">
      <Link to="/" className="text-sm font-medium text-indigo-600 hover:text-indigo-500">
        &larr; Back to dashboard
      </Link>

      <div className="mt-4 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">{quiz.title}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {quiz.subject} &middot; {quiz.gradeLevel}
          </p>
          {quiz.description && <p className="mt-2 text-sm text-slate-600">{quiz.description}</p>}
        </div>
        <div className="flex items-center gap-3">
          <Link
            to={`/quizzes/${quiz.id}/print`}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Export for students
          </Link>
          <button
            type="button"
            onClick={handleDelete}
            className="rounded-md border border-red-200 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50"
          >
            Delete quiz
          </button>
        </div>
      </div>

      <div className="mt-8 space-y-6">
        {quiz.questions.map((question, index) => (
          <div key={question.id ?? index} className="rounded-lg border border-slate-200 bg-white p-6">
            <p className="font-medium text-slate-900">
              {index + 1}. {question.questionText}
            </p>
            <ul className="mt-3 space-y-2">
              {question.options.map((option, optionIndex) => (
                <li
                  key={optionIndex}
                  className={`rounded-md border px-3 py-2 text-sm ${
                    optionIndex === question.correctOptionIndex
                      ? "border-green-300 bg-green-50 text-green-800"
                      : "border-slate-200 text-slate-700"
                  }`}
                >
                  {option}
                  {optionIndex === question.correctOptionIndex && (
                    <span className="ml-2 text-xs font-medium uppercase text-green-600">Correct</span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
