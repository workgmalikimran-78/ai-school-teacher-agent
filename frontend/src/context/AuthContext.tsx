import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { loginTeacher, registerTeacher } from "../api/auth";
import { TOKEN_STORAGE_KEY } from "../api/client";
import type { LoginPayload, RegisterPayload } from "../types/auth";

const TEACHER_STORAGE_KEY = "ai-school-teacher.teacher";

interface AuthenticatedTeacher {
  teacherId: string;
  fullName: string;
  email: string;
}

interface AuthContextValue {
  teacher: AuthenticatedTeacher | null;
  login: (payload: LoginPayload) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function readStoredTeacher(): AuthenticatedTeacher | null {
  const raw = localStorage.getItem(TEACHER_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthenticatedTeacher;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [teacher, setTeacher] = useState<AuthenticatedTeacher | null>(readStoredTeacher);

  const persistSession = (auth: { token: string; teacherId: string; fullName: string; email: string }) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, auth.token);
    const nextTeacher = { teacherId: auth.teacherId, fullName: auth.fullName, email: auth.email };
    localStorage.setItem(TEACHER_STORAGE_KEY, JSON.stringify(nextTeacher));
    setTeacher(nextTeacher);
  };

  const login = async (payload: LoginPayload) => {
    persistSession(await loginTeacher(payload));
  };

  const register = async (payload: RegisterPayload) => {
    persistSession(await registerTeacher(payload));
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(TEACHER_STORAGE_KEY);
    setTeacher(null);
  };

  const value = useMemo(() => ({ teacher, login, register, logout }), [teacher]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
