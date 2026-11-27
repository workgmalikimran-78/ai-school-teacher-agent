import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { deleteQuiz, listQuizzes } from "../api/quizzes";
import { extractErrorMessage } from "../api/errors";
import type { QuizSummary } from "../types/quiz";

export function DashboardPage() {
  const [quizzes, setQuizzes] = useState<QuizSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadQuizzes = async () => {
    setLoading(true);
    setError(null);
    try {
      setQuizzes(await listQuizzes());
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load quizzes."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQuizzes();
  }, []);

  const handleDelete = async (id: string) => {
    if (!window.confirm("Delete this quiz? This cannot be undone.")) return;
    await deleteQuiz(id);
    setQuizzes((current) => current.filter((quiz) => quiz.id !== id));
  };

  return (
    <div className="mx-auto max-w-5xl px-6 py-10">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Your Quizzes</h1>
          <p className="mt-1 text-sm text-slate-500">Create and manage quizzes for your classes.</p>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/materials/upload"
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            + Upload Material
          </Link>
          <Link
            to="/quizzes/new"
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
          >
            + Create Quiz
          </Link>
        </div>
      </div>

      {loading && <p className="mt-8 text-sm text-slate-500">Loading quizzes...</p>}
      {error && <p className="mt-8 text-sm text-red-600">{error}</p>}

      {!loading && !error && quizzes.length === 0 && (
        <div className="mt-8 rounded-lg border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
          No quizzes yet. Click "Create Quiz" to build your first one.
        </div>
      )}

      {!loading && quizzes.length > 0 && (
        <ul className="mt-8 divide-y divide-slate-200 rounded-lg border border-slate-200 bg-white">
          {quizzes.map((quiz) => (
            <li key={quiz.id} className="flex items-center justify-between px-5 py-4">
              <div>
                <Link to={`/quizzes/${quiz.id}`} className="font-medium text-slate-900 hover:text-indigo-600">
                  {quiz.title}
                </Link>
                <p className="mt-0.5 text-sm text-slate-500">
                  {quiz.subject} &middot; {quiz.gradeLevel} &middot; {quiz.questionCount}{" "}
                  {quiz.questionCount === 1 ? "question" : "questions"}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <Link to={`/quizzes/${quiz.id}`} className="text-sm font-medium text-indigo-600 hover:text-indigo-500">
                  View
                </Link>
                <button
                  type="button"
                  onClick={() => handleDelete(quiz.id)}
                  className="text-sm font-medium text-red-600 hover:text-red-500"
                >
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
