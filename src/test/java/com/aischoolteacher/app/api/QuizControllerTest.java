package com.aischoolteacher.app.api;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.authentication;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.aischoolteacher.app.api.dto.GenerateQuestionsResponse;
import com.aischoolteacher.app.api.dto.GeneratedQuestion;
import com.aischoolteacher.app.api.dto.QuizQuestionResponse;
import com.aischoolteacher.app.api.dto.QuizResponse;
import com.aischoolteacher.app.application.service.QuizService;
import com.aischoolteacher.app.client.AiEngineClient;
import com.aischoolteacher.app.domain.GradeLevel;
import com.aischoolteacher.app.security.TeacherAuthenticationToken;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(QuizController.class)
class QuizControllerTest {

    private static final UUID TEACHER_ID = UUID.randomUUID();

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private QuizService quizService;

    @MockBean
    private AiEngineClient aiEngineClient;

    @Test
    void generateQuestions_returnsAiEngineClientResponse() throws Exception {
        GenerateQuestionsResponse response = new GenerateQuestionsResponse(
                "Fractions Quiz", List.of(new GeneratedQuestion("What is 1/2 + 1/2?", List.of("1", "2", "1/4"), 0)));

        when(aiEngineClient.generateQuestions(any())).thenReturn(response);

        String body = """
                {"topic": "fractions", "gradeLevel": "Grade 5", "subject": "Math", "questionCount": 5}
                """;

        mockMvc.perform(post("/api/v1/quizzes/generate-questions")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.suggestedTitle").value("Fractions Quiz"))
                .andExpect(jsonPath("$.questions[0].questionText").value("What is 1/2 + 1/2?"));
    }

    @Test
    void generateQuestions_rejectsMissingTopic() throws Exception {
        String body = """
                {"topic": "", "gradeLevel": "Grade 5", "subject": "Math", "questionCount": 5}
                """;

        mockMvc.perform(post("/api/v1/quizzes/generate-questions")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isBadRequest());
    }

    @Test
    void createQuiz_returnsCreatedQuiz() throws Exception {
        UUID quizId = UUID.randomUUID();
        QuizResponse response = new QuizResponse(
                quizId,
                "Fractions Basics",
                "Math",
                GradeLevel.GRADE_5,
                "Intro to fractions",
                Instant.now(),
                Instant.now(),
                List.of(new QuizQuestionResponse(UUID.randomUUID(), "What is 1/2 + 1/2?", List.of("1", "2", "0"), 0)));

        when(quizService.createQuiz(eq(TEACHER_ID), any())).thenReturn(response);

        String body = """
                {
                  "title": "Fractions Basics",
                  "subject": "Math",
                  "gradeLevel": "Grade 5",
                  "description": "Intro to fractions",
                  "questions": [
                    {"questionText": "What is 1/2 + 1/2?", "options": ["1", "2", "0"], "correctOptionIndex": 0}
                  ]
                }
                """;

        mockMvc.perform(post("/api/v1/quizzes")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.id").value(quizId.toString()))
                .andExpect(jsonPath("$.gradeLevel").value("Grade 5"));
    }

    @Test
    void createQuiz_rejectsMissingQuestions() throws Exception {
        String body = """
                {"title": "Empty Quiz", "subject": "Math", "gradeLevel": "Grade 5", "questions": []}
                """;

        mockMvc.perform(post("/api/v1/quizzes")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isBadRequest());
    }

    @Test
    void listQuizzes_scopedToAuthenticatedTeacher() throws Exception {
        when(quizService.listQuizzes(eq(TEACHER_ID), eq(null))).thenReturn(List.of());

        mockMvc.perform(get("/api/v1/quizzes").with(authentication(new TeacherAuthenticationToken(TEACHER_ID))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$").isArray());
    }
}
