package com.aischoolteacher.app.application.service;

import com.aischoolteacher.app.api.dto.AuditEventRequest;
import com.aischoolteacher.app.domain.AuditEvent;
import com.aischoolteacher.app.repository.AuditEventRepository;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuditService {

    private final AuditEventRepository auditEventRepository;

    public AuditService(AuditEventRepository auditEventRepository) {
        this.auditEventRepository = auditEventRepository;
    }

    @Transactional
    public void recordEvent(AuditEventRequest request) {
        AuditEvent event = new AuditEvent(
                request.requestId(),
                request.actorId(),
                request.agentName(),
                request.workflowName(),
                request.modelName(),
                request.promptVersion(),
                join(request.toolInvocations()),
                join(request.retrievedDocumentIds()),
                join(request.guardrailDecisions()),
                request.responseStatus(),
                request.executionDurationMs());

        auditEventRepository.save(event);
    }

    private String join(List<String> values) {
        return (values == null || values.isEmpty()) ? null : String.join(",", values);
    }
}
