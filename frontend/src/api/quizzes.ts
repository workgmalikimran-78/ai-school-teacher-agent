import apiClient from "./client";
import type {
  GenerateQuestionsRequest,
  GenerateQuestionsResponse,
  Quiz,
  QuizCreateRequest,
  QuizSummary,
} from "../types/quiz";

export async function listQuizzes(): Promise<QuizSummary[]> {
  const { data } = await apiClient.get<QuizSummary[]>("/quizzes");
  return data;
}

export async function getQuiz(id: string): Promise<Quiz> {
  const { data } = await apiClient.get<Quiz>(`/quizzes/${id}`);
  return data;
}

export async function createQuiz(payload: QuizCreateRequest): Promise<Quiz> {
  const { data } = await apiClient.post<Quiz>("/quizzes", payload);
  return data;
}

export async function updateQuiz(id: string, payload: QuizCreateRequest): Promise<Quiz> {
  const { data } = await apiClient.put<Quiz>(`/quizzes/${id}`, payload);
  return data;
}

export async function deleteQuiz(id: string): Promise<void> {
  await apiClient.delete(`/quizzes/${id}`);
}

export async function generateQuizQuestions(
  payload: GenerateQuestionsRequest,
): Promise<GenerateQuestionsResponse> {
  const { data } = await apiClient.post<GenerateQuestionsResponse>("/quizzes/generate-questions", payload);
  return data;
}
