package com.aischoolteacher.app.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "audit_events")
public class AuditEvent {

    @Id
    private UUID id;

    @Column(name = "request_id", nullable = false)
    private String requestId;

    @Column(name = "actor_id")
    private String actorId;

    @Column(name = "agent_name", nullable = false)
    private String agentName;

    @Column(name = "workflow_name", nullable = false)
    private String workflowName;

    @Column(name = "model_name")
    private String modelName;

    @Column(name = "prompt_version")
    private String promptVersion;

    @Column(name = "tool_invocations", columnDefinition = "text")
    private String toolInvocations;

    @Column(name = "retrieved_document_ids", columnDefinition = "text")
    private String retrievedDocumentIds;

    @Column(name = "guardrail_decisions", columnDefinition = "text")
    private String guardrailDecisions;

    @Column(name = "response_status", nullable = false)
    private String responseStatus;

    @Column(name = "execution_duration_ms")
    private Integer executionDurationMs;

    @Column(name = "recorded_at", nullable = false)
    private Instant recordedAt;

    protected AuditEvent() {
    }

    public AuditEvent(
            String requestId,
            String actorId,
            String agentName,
            String workflowName,
            String modelName,
            String promptVersion,
            String toolInvocations,
            String retrievedDocumentIds,
            String guardrailDecisions,
            String responseStatus,
            Integer executionDurationMs) {
        this.id = UUID.randomUUID();
        this.requestId = requestId;
        this.actorId = actorId;
        this.agentName = agentName;
        this.workflowName = workflowName;
        this.modelName = modelName;
        this.promptVersion = promptVersion;
        this.toolInvocations = toolInvocations;
        this.retrievedDocumentIds = retrievedDocumentIds;
        this.guardrailDecisions = guardrailDecisions;
        this.responseStatus = responseStatus;
        this.executionDurationMs = executionDurationMs;
        this.recordedAt = Instant.now();
    }

    public UUID getId() {
        return id;
    }

    public String getRequestId() {
        return requestId;
    }

    public String getActorId() {
        return actorId;
    }

    public String getAgentName() {
        return agentName;
    }

    public String getWorkflowName() {
        return workflowName;
    }

    public String getModelName() {
        return modelName;
    }

    public String getPromptVersion() {
        return promptVersion;
    }

    public String getToolInvocations() {
        return toolInvocations;
    }

    public String getRetrievedDocumentIds() {
        return retrievedDocumentIds;
    }

    public String getGuardrailDecisions() {
        return guardrailDecisions;
    }

    public String getResponseStatus() {
        return responseStatus;
    }

    public Integer getExecutionDurationMs() {
        return executionDurationMs;
    }

    public Instant getRecordedAt() {
        return recordedAt;
    }
}
