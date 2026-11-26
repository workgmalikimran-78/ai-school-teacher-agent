package com.aischoolteacher.app;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

@Testcontainers
@SpringBootTest
@AutoConfigureMockMvc
class QuizWorkflowIntegrationTest {

    @Container
    static PostgreSQLContainer<?> postgres = new PostgreSQLContainer<>("postgres:16-alpine")
            .withDatabaseName("ai_school_teacher_test")
            .withUsername("test")
            .withPassword("test");

    @DynamicPropertySource
    static void registerDatasourceProperties(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", postgres::getJdbcUrl);
        registry.add("spring.datasource.username", postgres::getUsername);
        registry.add("spring.datasource.password", postgres::getPassword);
    }

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    private String registerAndGetToken(String email) throws Exception {
        String body = """
                {"fullName": "Test Teacher", "email": "%s", "password": "password123"}
                """.formatted(email);

        String response = mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isCreated())
                .andReturn()
                .getResponse()
                .getContentAsString();

        return objectMapper.readTree(response).get("token").asText();
    }

    @Test
    void quizzes_areScopedToAuthenticatedTeacher_andRejectedWithoutAToken() throws Exception {
        String teacherOneToken = registerAndGetToken("teacher-one@example.com");
        String teacherTwoToken = registerAndGetToken("teacher-two@example.com");

        String createBody = """
                {
                  "title": "Fractions Basics",
                  "subject": "Math",
                  "gradeLevel": "Grade 5",
                  "questions": [
                    {"questionText": "What is 1/2 + 1/2?", "options": ["1", "2", "0"], "correctOptionIndex": 0}
                  ]
                }
                """;

        String createResponse = mockMvc.perform(post("/api/v1/quizzes")
                        .header("Authorization", "Bearer " + teacherOneToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(createBody))
                .andExpect(status().isCreated())
                .andReturn()
                .getResponse()
                .getContentAsString();
        JsonNode created = objectMapper.readTree(createResponse);
        String quizId = created.get("id").asText();

        mockMvc.perform(get("/api/v1/quizzes").header("Authorization", "Bearer " + teacherOneToken))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/v1/quizzes/" + quizId).header("Authorization", "Bearer " + teacherTwoToken))
                .andExpect(status().isNotFound());

        mockMvc.perform(get("/api/v1/quizzes/" + quizId)).andExpect(status().isUnauthorized());

        assertThat(created.get("gradeLevel").asText()).isEqualTo("Grade 5");
    }
}
