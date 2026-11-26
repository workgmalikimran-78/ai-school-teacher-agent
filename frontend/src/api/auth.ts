import apiClient from "./client";
import type { AuthResponse, LoginPayload, RegisterPayload } from "../types/auth";

export async function registerTeacher(payload: RegisterPayload): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>("/auth/register", payload);
  return data;
}

export async function loginTeacher(payload: LoginPayload): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>("/auth/login", payload);
  return data;
}
