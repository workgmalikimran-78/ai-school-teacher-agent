package com.aischoolteacher.app.api.dto;

import jakarta.validation.constraints.NotBlank;
import java.util.List;

public record AuditEventRequest(
        @NotBlank String requestId,
        String actorId,
        @NotBlank String agentName,
        @NotBlank String workflowName,
        String modelName,
        String promptVersion,
        List<String> toolInvocations,
        List<String> retrievedDocumentIds,
        List<String> guardrailDecisions,
        @NotBlank String responseStatus,
        Integer executionDurationMs) {
}
