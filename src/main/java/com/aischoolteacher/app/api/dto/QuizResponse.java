package com.aischoolteacher.app.api.dto;

import com.aischoolteacher.app.domain.GradeLevel;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

public record QuizResponse(
        UUID id,
        String title,
        String subject,
        GradeLevel gradeLevel,
        String description,
        Instant createdAt,
        Instant updatedAt,
        List<QuizQuestionResponse> questions) {
}
