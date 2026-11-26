package com.aischoolteacher.app.api;

import com.aischoolteacher.app.api.dto.AuditEventRequest;
import com.aischoolteacher.app.application.service.AuditService;
import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Service-to-service only: the Python AI engine posts audit events here. Not part of the public API
 * (see SecurityConfig — `/internal/**` is excluded from normal JWT auth) and protected instead by a
 * shared secret header, since there is no teacher/student identity to authenticate against for a
 * machine-to-machine call.
 */
@RestController
@RequestMapping("/internal/v1/audit-events")
public class AuditEventController {

    private final AuditService auditService;
    private final String internalApiKey;
    private final Counter acceptedCounter;
    private final Counter rejectedCounter;

    public AuditEventController(
            AuditService auditService,
            @Value("${internal-api.key:dev-only-insecure-internal-key-change-me}") String internalApiKey,
            MeterRegistry meterRegistry) {
        this.auditService = auditService;
        this.internalApiKey = internalApiKey;
        this.acceptedCounter = Counter.builder("audit_events_received_total")
                .description("Audit events received from the AI engine, by outcome.")
                .tag("outcome", "accepted")
                .register(meterRegistry);
        this.rejectedCounter = Counter.builder("audit_events_received_total")
                .description("Audit events received from the AI engine, by outcome.")
                .tag("outcome", "rejected_unauthorized")
                .register(meterRegistry);
    }

    @PostMapping
    public ResponseEntity<Void> recordEvent(
            @RequestHeader(value = "X-Internal-Api-Key", required = false) String apiKey,
            @Valid @RequestBody AuditEventRequest request) {
        if (apiKey == null || !apiKey.equals(internalApiKey)) {
            rejectedCounter.increment();
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).build();
        }

        auditService.recordEvent(request);
        acceptedCounter.increment();
        return ResponseEntity.status(HttpStatus.CREATED).build();
    }
}
