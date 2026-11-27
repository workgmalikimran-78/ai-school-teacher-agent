import apiClient from "./client";
import type { UploadMaterialResponse } from "../types/knowledge";

export interface UploadMaterialRequest {
  file: File;
  subject: string;
  gradeLevel: string;
  chapter?: string;
  topic?: string;
  curriculum?: string;
  source?: string;
}

export async function uploadMaterial(payload: UploadMaterialRequest): Promise<UploadMaterialResponse> {
  const formData = new FormData();
  formData.append("file", payload.file);
  formData.append("subject", payload.subject);
  formData.append("gradeLevel", payload.gradeLevel);
  if (payload.chapter) formData.append("chapter", payload.chapter);
  if (payload.topic) formData.append("topic", payload.topic);
  if (payload.curriculum) formData.append("curriculum", payload.curriculum);
  if (payload.source) formData.append("source", payload.source);

  const { data } = await apiClient.post<UploadMaterialResponse>("/knowledge/upload", formData);
  return data;
}
