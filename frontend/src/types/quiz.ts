export const GRADE_LEVELS = [
  "Grade 1",
  "Grade 2",
  "Grade 3",
  "Grade 4",
  "Grade 5",
  "Grade 6",
  "Grade 7",
  "Grade 8",
  "Grade 9",
  "Grade 10",
  "Grade 11",
  "Grade 12",
] as const;

export type GradeLevel = (typeof GRADE_LEVELS)[number];

export interface QuizQuestion {
  id?: string;
  questionText: string;
  options: string[];
  correctOptionIndex: number;
}

export interface QuizCreateRequest {
  title: string;
  subject: string;
  gradeLevel: GradeLevel;
  description?: string;
  questions: QuizQuestion[];
}

export interface GenerateQuestionsRequest {
  topic: string;
  gradeLevel: GradeLevel;
  subject?: string;
  questionCount: number;
}

export interface GenerateQuestionsResponse {
  suggestedTitle: string;
  questions: QuizQuestion[];
}

export interface QuizSummary {
  id: string;
  title: string;
  subject: string;
  gradeLevel: GradeLevel;
  questionCount: number;
  createdAt: string;
}

export interface Quiz {
  id: string;
  title: string;
  subject: string;
  gradeLevel: GradeLevel;
  description?: string;
  createdAt: string;
  updatedAt: string;
  questions: QuizQuestion[];
}
