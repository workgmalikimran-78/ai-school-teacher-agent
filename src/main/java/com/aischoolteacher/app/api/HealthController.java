package com.aischoolteacher.app.api;

import com.aischoolteacher.app.api.dto.HealthResponse;
import com.aischoolteacher.app.client.AiEngineClient;
import java.time.Instant;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/health")
public class HealthController {

    private final AiEngineClient aiEngineClient;

    public HealthController(AiEngineClient aiEngineClient) {
        this.aiEngineClient = aiEngineClient;
    }

    @GetMapping
    public HealthResponse health() {
        return HealthResponse.ok("ai-school-teacher-agent");
    }

    @GetMapping("/ai-engine")
    public HealthResponse aiEngineHealth() {
        AiEngineClient.AiEngineHealth aiEngineHealth = aiEngineClient.checkHealth();
        return new HealthResponse(aiEngineHealth.status(), aiEngineHealth.service(), Instant.now());
    }
}
