import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { uploadMaterial } from "../api/knowledge";
import { extractErrorMessage } from "../api/errors";
import { GRADE_LEVELS, type GradeLevel } from "../types/quiz";
import type { UploadMaterialResponse } from "../types/knowledge";

export function UploadMaterialPage() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [subject, setSubject] = useState("");
  const [gradeLevel, setGradeLevel] = useState<GradeLevel>(GRADE_LEVELS[0]);
  const [chapter, setChapter] = useState("");
  const [topic, setTopic] = useState("");
  const [curriculum, setCurriculum] = useState("");
  const [source, setSource] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<UploadMaterialResponse | null>(null);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setResult(null);

    if (!file) {
      setError("Choose a .txt or .pdf file to upload.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await uploadMaterial({
        file,
        subject,
        gradeLevel,
        chapter: chapter.trim() || undefined,
        topic: topic.trim() || undefined,
        curriculum: curriculum.trim() || undefined,
        source: source.trim() || undefined,
      });
      setResult(response);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to upload this document. Please try again."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl px-6 py-10">
      <Link to="/" className="text-sm font-medium text-indigo-600 hover:text-indigo-500">
        &larr; Back to dashboard
      </Link>

      <h1 className="mt-4 text-2xl font-semibold text-slate-900">Upload Curriculum Material</h1>
      <p className="mt-1 text-sm text-slate-500">
        Upload an approved textbook excerpt or curriculum document (.txt or .pdf). The AI tutor will retrieve
        and cite it when explaining matching topics for this subject and grade level.
      </p>

      {result ? (
        <div className="mt-8 rounded-lg border border-green-200 bg-green-50 p-6">
          <p className="font-medium text-green-800">Uploaded successfully</p>
          <p className="mt-2 text-sm text-green-700">
            "{result.filename}" was split into {result.chunkCount}{" "}
            {result.chunkCount === 1 ? "chunk" : "chunks"} and is now available for {result.subject} &middot;{" "}
            {result.gradeLevel}.
          </p>
          <div className="mt-4 flex gap-3">
            <button
              type="button"
              onClick={() => setResult(null)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              Upload another
            </button>
            <button
              type="button"
              onClick={() => navigate("/")}
              className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500"
            >
              Back to dashboard
            </button>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="mt-8 space-y-4 rounded-lg border border-slate-200 bg-white p-6">
          <div>
            <label htmlFor="file" className="block text-sm font-medium text-slate-700">
              Document (.txt or .pdf)
            </label>
            <input
              id="file"
              type="file"
              accept=".txt,.pdf"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm file:mr-3 file:rounded file:border-0 file:bg-slate-100 file:px-3 file:py-1.5 file:text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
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

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="chapter" className="block text-sm font-medium text-slate-700">
                Chapter <span className="text-slate-400">(optional)</span>
              </label>
              <input
                id="chapter"
                value={chapter}
                onChange={(e) => setChapter(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="topic" className="block text-sm font-medium text-slate-700">
                Topic <span className="text-slate-400">(optional)</span>
              </label>
              <input
                id="topic"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="curriculum" className="block text-sm font-medium text-slate-700">
                Curriculum <span className="text-slate-400">(optional)</span>
              </label>
              <input
                id="curriculum"
                placeholder="e.g. Common Core"
                value={curriculum}
                onChange={(e) => setCurriculum(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="source" className="block text-sm font-medium text-slate-700">
                Source <span className="text-slate-400">(optional)</span>
              </label>
              <input
                id="source"
                placeholder="e.g. Grade 5 Math Textbook"
                value={source}
                onChange={(e) => setSource(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-60"
            >
              {submitting ? "Uploading..." : "Upload"}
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
      )}
    </div>
  );
}
