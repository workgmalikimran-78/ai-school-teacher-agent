package com.aischoolteacher.app.api;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.authentication;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.aischoolteacher.app.api.dto.TeacherExplanationResponse;
import com.aischoolteacher.app.client.AiEngineClient;
import com.aischoolteacher.app.security.TeacherAuthenticationToken;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(TeacherController.class)
class TeacherControllerTest {

    private static final UUID TEACHER_ID = UUID.randomUUID();

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private AiEngineClient aiEngineClient;

    @Test
    void explain_returnsAiEngineResponse() throws Exception {
        when(aiEngineClient.explainConcept(any())).thenReturn(
                new TeacherExplanationResponse(
                        "A fraction represents a part of a whole.",
                        List.of("Numerator is on top", "Denominator is on the bottom"),
                        "What fraction of a pizza is one slice out of eight?",
                        List.of()));

        String body = """
                {"question": "What is a fraction?", "gradeLevel": "Grade 5", "subject": "Math"}
                """;

        mockMvc.perform(post("/api/v1/teacher/explain")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.explanation").value("A fraction represents a part of a whole."))
                .andExpect(jsonPath("$.keyPoints.length()").value(2));
    }

    @Test
    void explain_rejectsBlankQuestion() throws Exception {
        String body = """
                {"question": "", "gradeLevel": "Grade 5"}
                """;

        mockMvc.perform(post("/api/v1/teacher/explain")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isBadRequest());
    }

    @Test
    void explain_withoutAuthentication_isRejected() throws Exception {
        String body = """
                {"question": "What is a fraction?", "gradeLevel": "Grade 5"}
                """;

        mockMvc.perform(post("/api/v1/teacher/explain")
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isUnauthorized());
    }
}
