package com.aischoolteacher.app.api.dto;

import com.aischoolteacher.app.domain.GradeLevel;
import java.time.Instant;
import java.util.UUID;

public record QuizSummaryResponse(
        UUID id,
        String title,
        String subject,
        GradeLevel gradeLevel,
        int questionCount,
        Instant createdAt) {
}
