export interface AuthResponse {
  token: string;
  teacherId: string;
  fullName: string;
  email: string;
}

export interface RegisterPayload {
  fullName: string;
  email: string;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ApiErrorBody {
  message?: string;
}
