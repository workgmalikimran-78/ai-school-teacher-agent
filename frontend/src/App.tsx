import { Navigate, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { useAuth } from "./context/AuthContext";
import { CreateQuizPage } from "./pages/CreateQuizPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { QuizDetailPage } from "./pages/QuizDetailPage";
import { QuizPrintPage } from "./pages/QuizPrintPage";
import { RegisterPage } from "./pages/RegisterPage";
import { UploadMaterialPage } from "./pages/UploadMaterialPage";

function App() {
  const { teacher } = useAuth();

  return (
    <div className="min-h-screen">
      <Navbar />
      <Routes>
        <Route path="/login" element={teacher ? <Navigate to="/" replace /> : <LoginPage />} />
        <Route path="/register" element={teacher ? <Navigate to="/" replace /> : <RegisterPage />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/quizzes/new"
          element={
            <ProtectedRoute>
              <CreateQuizPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/quizzes/:quizId"
          element={
            <ProtectedRoute>
              <QuizDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/quizzes/:quizId/print"
          element={
            <ProtectedRoute>
              <QuizPrintPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/materials/upload"
          element={
            <ProtectedRoute>
              <UploadMaterialPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}

export default App;
