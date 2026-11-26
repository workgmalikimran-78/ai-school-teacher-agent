package com.aischoolteacher.app;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.actuate.observability.AutoConfigureObservability;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

@Testcontainers
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
// Spring Boot disables metrics/tracing auto-configuration by default inside @SpringBootTest (to keep
// most tests fast) — confirmed empirically: without this, /actuator/prometheus 404s under test even
// though it works perfectly in a real running app. This opts back in for this one metrics-focused test.
@AutoConfigureObservability
class PrometheusMetricsEndpointTest {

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
    private TestRestTemplate restTemplate;

    @Test
    void prometheusEndpoint_isExposedAndIncludesHttpServerAndCustomAuditMetrics() {
        // Exercise the audit endpoint once first (deliberately without the internal API key, so it's
        // rejected but still reaches the counter-increment code — see AuditEventControllerTest for the
        // equivalent 401 case) so audit_events_received_total (the custom metric added in
        // AuditEventController — see ARCHITECTURE_DECISIONS.md Phase 6 notes) has at least one sample.
        String body = """
                {"requestId": "req-metrics-test", "agentName": "teacher_agent", "workflowName": "teacher_graph", "responseStatus": "success"}
                """;
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        restTemplate.postForEntity("/internal/v1/audit-events", new HttpEntity<>(body, headers), Void.class);

        ResponseEntity<String> response = restTemplate.getForEntity("/actuator/prometheus", String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(response.getBody()).contains("http_server_requests_seconds_count");
        assertThat(response.getBody()).contains("audit_events_received_total");
    }
}
