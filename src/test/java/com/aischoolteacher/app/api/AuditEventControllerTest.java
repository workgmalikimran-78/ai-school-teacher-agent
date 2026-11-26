package com.aischoolteacher.app.api;

import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.aischoolteacher.app.application.service.AuditService;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.context.TestPropertySource;

@WebMvcTest(AuditEventController.class)
@AutoConfigureMockMvc(addFilters = false)
// AuditEventController now depends on a MeterRegistry (custom metrics — see ARCHITECTURE_DECISIONS.md
// Phase 6 notes); @WebMvcTest's minimal slice doesn't auto-provide one, and Spring Boot 3.x removed the
// old @AutoConfigureMetrics test annotation — a plain test bean is the most direct, dependency-free fix.
@Import(AuditEventControllerTest.MeterRegistryTestConfig.class)
@TestPropertySource(properties = "internal-api.key=test-internal-key")
class AuditEventControllerTest {

    @TestConfiguration
    static class MeterRegistryTestConfig {
        @Bean
        MeterRegistry meterRegistry() {
            return new SimpleMeterRegistry();
        }
    }

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private AuditService auditService;

    private static final String BODY = """
            {
              "requestId": "req-123",
              "agentName": "teacher_agent",
              "workflowName": "teacher_graph",
              "modelName": "claude-sonnet-5",
              "promptVersion": "teacher-v1",
              "toolInvocations": [],
              "retrievedDocumentIds": ["doc-1"],
              "guardrailDecisions": ["input:prompt_injection:block"],
              "responseStatus": "success",
              "executionDurationMs": 420
            }
            """;

    @Test
    void recordEvent_withCorrectApiKey_persistsAndReturns201() throws Exception {
        mockMvc.perform(post("/internal/v1/audit-events")
                        .header("X-Internal-Api-Key", "test-internal-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(BODY))
                .andExpect(status().isCreated());

        verify(auditService).recordEvent(org.mockito.ArgumentMatchers.any());
    }

    @Test
    void recordEvent_withWrongApiKey_isRejected() throws Exception {
        mockMvc.perform(post("/internal/v1/audit-events")
                        .header("X-Internal-Api-Key", "wrong-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(BODY))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void recordEvent_withMissingApiKey_isRejected() throws Exception {
        mockMvc.perform(post("/internal/v1/audit-events")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(BODY))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void recordEvent_rejectsBlankRequestId() throws Exception {
        String body = """
                {"requestId": "", "agentName": "teacher_agent", "workflowName": "teacher_graph", "responseStatus": "success"}
                """;

        mockMvc.perform(post("/internal/v1/audit-events")
                        .header("X-Internal-Api-Key", "test-internal-key")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isBadRequest());
    }
}
