import type { GradeLevel } from "./quiz";

export interface UploadMaterialResponse {
  documentId: string;
  filename: string;
  chunkCount: number;
  subject: string;
  gradeLevel: GradeLevel;
}
